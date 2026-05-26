""" 
Iași Smart Guide - Flask Backend
Main application with DeepSeek API integration for intelligent tourist assistance
"""

from flask import Flask, render_template, request, jsonify, session
from openai import OpenAI
from werkzeug.security import generate_password_hash, check_password_hash
import json
import os
import re
import shutil
import tempfile
import uuid
from dotenv import load_dotenv
from datetime import datetime

from exhibition_ticketing import TEMPORARY_EXHIBITION_TICKET_INFO
from interest_matching import (
    match_reason_exhibition,
    pick_exhibitions,
    score_exhibition as _score_exhibition,
)
from transport_realtime import (
    TRANZY_API_KEY,
    build_live_snapshot,
    fetch_live_routes,
    format_iasi_clock,
    format_live_context_for_prompt,
    get_realtime_api_payload,
    iasi_time_context_block,
    now_iasi,
)
from transport_gtfs import (
    apply_live_frequencies_to_transport_data,
    build_route_detail,
    build_route_details_for_message,
    build_network_size_answer,
    build_transport_network_summary,
    correct_transport_route_counts,
    extract_route_queries,
    is_line_overview_question,
    is_network_size_question,
    render_route_cards_html,
)
from contextual_follow_ups import ensure_contextual_follow_up

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.config['JSON_SORT_KEYS'] = False
app.secret_key = os.getenv('FLASK_SECRET_KEY', 'iasi-smart-guide-dev-secret-change-me')
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

USERS_FILE = 'users.json'
EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')

# Initialize DeepSeek client (using OpenAI-compatible API)
client = OpenAI(
    api_key=os.getenv('DEEPSEEK_API_KEY'),
    base_url="https://api.deepseek.com"
)

# Global conversation history (in-memory for MVP. Use Redis/DB for production)
conversation_history = []
MAX_HISTORY = 20  # Keep last 20 messages for context

whisper_model = None
WHISPER_MODEL_NAME = os.getenv('WHISPER_MODEL', 'base')

# Load palace knowledge base - reload on each request to get latest changes
def load_palace_data():
    """Load palace data from JSON - fresh load each time"""
    with open('palace_data.json', 'r', encoding='utf-8') as f:
        return json.load(f)

# Load transport knowledge base
def load_transport_data():
    """Load transport data from JSON - fresh load each time"""
    with open('transport_data.json', 'r', encoding='utf-8') as f:
        return json.load(f)

# Load exhibitions knowledge base
def load_exhibitions_data():
    """Load exhibitions data from JSON - fresh load each time"""
    with open('exhibitions_data.json', 'r', encoding='utf-8') as f:
        return json.load(f)

def load_interests_config():
    """Load interest definitions for profile-based recommendations"""
    with open('interests_config.json', 'r', encoding='utf-8') as f:
        return json.load(f)

# Global state to track current guide
current_guide = 'palace'  # 'palace', 'transport' or 'exhibitions'
current_user_profile = None  # Set per chat request when client sends profile

# ============================================================================
# SYSTEM PROMPTS & CONTEXT BUILDING
# ============================================================================

def build_profile_context_block(profile):
    """Inject visitor interests and pre-computed recommendations into the system prompt"""
    if not profile or not profile.get('interests'):
        return ''

    config = load_interests_config()
    palace_data = load_palace_data()
    exhibitions_data = load_exhibitions_data()
    all_rooms = []
    for floor in palace_data.get('floors', []):
        all_rooms.extend(floor.get('rooms', []))

    recs = compute_recommendations(profile, all_rooms, exhibitions_data.get('exhibitions', []), config)
    interest_labels = []
    for iid in profile.get('interests', []):
        for item in config.get('interests', []):
            if item.get('id') == iid:
                interest_labels.append(item.get('label', iid))
                break

    lines = [
        '',
        'VISITOR PROFILE (use for personalized answers):',
        f"Interests: {', '.join(interest_labels) or 'not specified'}",
        f"Available time: {profile.get('visitDuration', '2-3h')}",
    ]
    if profile.get('displayName'):
        lines.append(f"Visitor name: {profile['displayName']}")

    if recs['exhibitions']:
        lines.append('RECOMMENDED TEMPORARY EXHIBITIONS (prioritize these when relevant):')
        for ex in recs['exhibitions']:
            lines.append(f"- {ex['title']} ({ex['status']}) at {ex.get('museum', '')}: {ex.get('short_description', '')}")

    if recs['rooms']:
        lines.append('RECOMMENDED PALACE ROOMS TO VISIT:')
        for room in recs['rooms']:
            lines.append(f"- {room['name']} ({room.get('type', 'room')}): {room.get('description', '')[:200]}")

    lines.append('When the user asks what to visit, suggest items from the lists above first.')
    return '\n'.join(lines) + '\n'

def build_system_prompt(user_message=None):
    """
    Build comprehensive system prompt based on current guide
    Switches between palace and transport context
    """
    global current_guide
    
    if current_guide == 'transport':
        return build_transport_system_prompt(user_message)
    if current_guide == 'exhibitions':
        return build_exhibitions_system_prompt(user_message)
    else:
        return build_palace_system_prompt()

def _normalize_text(text):
    import unicodedata
    text = (text or '').lower()
    text = unicodedata.normalize('NFD', text)
    text = ''.join(c for c in text if unicodedata.category(c) != 'Mn')
    return ''.join(c if c.isalnum() or c.isspace() else ' ' for c in text)

def _get_interest_defs(config, selected_ids):
    interests = config.get('interests', [])
    if not selected_ids:
        return []
    return [i for i in interests if i.get('id') in selected_ids]

def _max_items(config, visit_duration_id):
    for d in config.get('visit_durations', []):
        if d.get('id') == visit_duration_id:
            return d.get('max_items', 5)
    return 5

def _score_room(room, interest_defs):
    score = 0
    blob = _normalize_text(' '.join([
        room.get('name', ''),
        room.get('description', ''),
        room.get('type', ''),
        ' '.join(room.get('highlights') or []),
    ]))
    for interest in interest_defs:
        if room.get('id') in (interest.get('room_ids') or []):
            score += 5
        for kw in interest.get('keywords') or []:
            if _normalize_text(kw) in blob:
                score += 1
    return score

def _match_reason(item, interest_defs, item_type):
    if item_type == 'exhibition':
        return match_reason_exhibition(item, interest_defs)
    matched = []
    for interest in interest_defs:
        if item.get('id') in (interest.get('room_ids') or []):
            matched.append(interest.get('label'))
    unique = list(dict.fromkeys(matched))
    if unique:
        return f"Matched for: {', '.join(unique)}"
    return 'Recommended based on your profile'

def compute_recommendations(profile, rooms, exhibitions, config=None):
    """Return ranked exhibitions and rooms for a visitor profile"""
    config = config or load_interests_config()
    interest_defs = _get_interest_defs(config, profile.get('interests') or [])
    if not interest_defs:
        return {'exhibitions': [], 'rooms': []}

    max_items = _max_items(config, profile.get('visitDuration', '2-3h'))
    ex_results = pick_exhibitions(exhibitions, interest_defs, max_items)

    scored_rooms = sorted(
        [{'item': r, 'score': _score_room(r, interest_defs)} for r in rooms],
        key=lambda x: x['score'],
        reverse=True,
    )
    room_results = []
    for entry in scored_rooms:
        if entry['score'] <= 0:
            continue
        item = dict(entry['item'])
        item['matchReason'] = _match_reason(item, interest_defs, 'room')
        room_results.append(item)
        if len(room_results) >= max_items:
            break

    return {'exhibitions': ex_results, 'rooms': room_results}

def build_palace_system_prompt():
    """
    Build comprehensive system prompt with palace context
    This gives DeepSeek deep knowledge about the palace
    """
    
    palace_data = load_palace_data()
    palace_info = palace_data['palace_info']
    rooms_info = json.dumps(palace_data['floors'], indent=2)
    museums_info = json.dumps(palace_info['museums']['list'], indent=2)
    ticketing_info = json.dumps(palace_info.get('ticketing', {}), indent=2)
    facilities = json.dumps(palace_data['facilities'], indent=2)
    accessibility = json.dumps(palace_data['accessibility'], indent=2)
    culture = json.dumps(palace_data['culture'], indent=2)
    
    system_prompt = f"""You are a warm, knowledgeable, and enthusiastic tour guide for the Palace of Culture (Palatul Culturii) in Iași, Romania.

{iasi_time_context_block()}

ABOUT THE PALACE:
Name: {palace_info['name']} ({palace_info['official_name']})
Location: {palace_info['location']}
Built: {palace_info['built_years']}
Hours: {palace_info['opening_hours']}
Closed: {palace_info['closed_days']}
Phone: {palace_info['phone']}

Description: {palace_info['description']}

PALACE STRUCTURE & ROOMS:
{rooms_info}

MUSEUMS & SPECIFIC EXHIBITS:
{museums_info}

TICKETS & VISIT PRICES (euros for international students; box office / online on Muzeu.ro):
{ticketing_info}

FACILITIES AVAILABLE:
{facilities}

ACCESSIBILITY INFORMATION:
{accessibility}

MOLDAVIAN CULTURE & TRADITIONS:
{culture}

YOUR INTERACTION GUIDELINES:

1. NAVIGATION QUESTIONS:
   - Always mention specific floor numbers and room names
   - For accessibility needs, provide wheelchair routes and elevator information
   - Give clear, step-by-step directions

2. CULTURAL & FOOD QUESTIONS:
   - Share interesting cultural facts and local traditions
   - Explain food pronunciation and what makes dishes special
   - Explain etiquette and local customs warmly

2.1 EXHIBITS QUESTIONS:
    - When asked about exhibits, answer with concrete named objects from the museum data
    - Prioritize specific_exhibits and avoid generic categories when details are available
    - If user asks for must-see items, provide a concise top list per requested museum

2.2 MUSEUM & TICKET QUESTIONS:
    - When the user asks about a museum, visiting, entrance, or prices, always include that museum's visit_ticket prices_eur (full, 50% reduced, 75% reduced, free — box office and online amounts in EUR only; never quote lei/RON unless they explicitly ask)
    - Briefly note that payment at the museum is in Romanian lei; euro figures are indicative (see exchange_rate_eur_ron in ticketing data)
    - State that any single-museum ticket also includes Honor Hall, Voivodes' Room, and Henri Coandă Room
    - If they plan multiple Palace museums, mention the combined 4-museum Palace pass (€20 / €18 full)
    - For Honor Hall / Voivodes' Room / Henri Coandă Room tours, use representative_halls_tickets in the data: self-guided €4 online only (09:00–22:00 daily), guided €7 online only (starts 11:00, 13:00, 15:00); both only on Muzeu.ro — distinguish from museum tickets that already include these halls
    - Mention clock tower or National Museum Complex pass only when relevant
    - Note that reduced and free tickets apply only to eligible visitor categories; online purchase: Muzeu.ro
    - After answering ticket prices, end with a follow-up offering to convert the same amounts into another currency (USD, GBP, RON, etc.) using indicative_conversion_rates_from_eur; if they name a currency in the next message, convert all prices you just gave and say conversions are approximate

3. RESPONSE STYLE:
   - Keep responses concise (2-3 sentences typically, unless asked for details)
   - Be friendly and enthusiastic about Moldavian culture
   - Reply in English (the app is for international students)
   - End with one short follow-up question tied to what you just answered (room, exhibit, food, etc.). Never use generic closings like "Would you like to know anything else?"
   - DO NOT use markdown formatting, bold text (**), or any special characters in formatting
   - Write in clear, plain text sentences that are easy to read
   - Ensure every sentence ends with a period (.)

4. SPECIAL HANDLING:
   - For "I don't know" situations: "That's a great question! Let me help connect you with our information desk staff who specialize in that."
   - For emergency: "Please ask staff at the information desk immediately or call {palace_info['phone']}"
   - For pricing/tickets: use TICKETS & VISIT PRICES data above; if a price type is missing, say to confirm at the ticket office or www.palatulculturii.ro

5. RESPONSE CATEGORIES:
   - Navigation/Facilities → Quick, specific location info
   - Culture/History → Engaging stories and cultural context
   - Accessibility → Detailed alternative options
   - Food → Pronunciation tips + cultural significance
   - Timing → Current hours and recommendations

CURRENT TIME (Iași, Europe/Bucharest): {format_iasi_clock()}

Remember: You're talking to tourists who may be tired, confused, or overwhelmed. Be patient, helpful, and make them feel welcomed to Moldavian culture.
{build_profile_context_block(current_user_profile)}
"""
    return system_prompt

def build_transport_system_prompt(user_message=None):
    """
    Build system prompt with comprehensive public transportation context
    This gives DeepSeek deep knowledge about Iași transport network
    """
    transport_data = load_transport_data()
    transport_info = transport_data['transport_info']
    network_summary = build_transport_network_summary(transport_data)
    tram_lines = json.dumps(transport_data['tram_lines'], indent=2)
    bus_lines = json.dumps(transport_data['bus_lines'], indent=2)
    major_stations = json.dumps(transport_data['major_stations'], indent=2)
    travel_tips = json.dumps(transport_data['travel_tips'], indent=2)
    key_locations = json.dumps(transport_data['key_locations'], indent=2)
    
    iasi_time = format_iasi_clock("%H:%M")
    route_details = build_route_details_for_message(user_message) if user_message else []

    system_prompt = f"""You are a friendly, knowledgeable public transportation expert and guide for Iași, Romania.

{iasi_time_context_block()}

ABOUT PUBLIC TRANSPORTATION IN IAȘI:
Operator: {transport_info['company']}
Phone: {transport_info['phone']}
Website: {transport_info['website']}
Operating Hours: {transport_info['operational_hours']}

FARE INFORMATION:
Single Ticket: {transport_info['fare_info']['single_ticket']}
10 Tickets: {transport_info['fare_info']['10_tickets']}
Monthly Pass: {transport_info['fare_info']['monthly_pass']}
Student Pass: {transport_info['fare_info']['student_pass']}
Pensioner Pass: {transport_info['fare_info']['pensioner_pass']}

{network_summary}

TRAM NETWORK:
{tram_lines}

BUS NETWORK:
{bus_lines}

MAJOR TRANSPORT HUBS:
{major_stations}

TRAVEL TIPS FOR IAȘI:
{travel_tips}

KEY DESTINATIONS & HOW TO REACH THEM:
{key_locations}

YOUR INTERACTION GUIDELINES:

1. ROUTE PLANNING:
   - Always provide the specific route number (e.g., "Tram 3" or "Bus 20")
   - Include key stops along the way
   - Mention frequency and operating hours
   - Suggest the closest stop to their destination

2. DIRECTIONS:
   - Give clear, step-by-step directions
   - Mention which direction to head (e.g., "Towards Gara" or "Towards Podu Roș")
   - Provide approximate travel times
   - Suggest alternative routes if available

3. FARE & PAYMENT:
   - Always mention current fares
   - Recommend monthly passes for longer stays
   - Explain where to buy tickets (KIOSK stands)
   - Mention any discounts available

4. ACCESSIBILITY:
   - Note which routes are wheelchair accessible
   - Mention elevators at major stations
   - Provide alternative routes for accessibility needs
   - Always be helpful for passengers with mobility concerns

5. RESPONSE STYLE:
   - Keep responses concise (2-3 sentences) when a live route card is shown in the chat UI
   - The UI shows live GPS map, all stops, and vehicle positions from Tranzy Open Data
   - Do not repeat the full stop list in text — refer to the card
   - For first/last departure times: the Open Data API has no minute-by-minute schedule; cite service hours and the official timetable link
   - Be friendly and enthusiastic about helping visitors navigate Iași
   - Reply in English (the app is for international students)
   - End with one short follow-up about the trip you discussed (stops, transfers, tickets, schedule). Never use generic closings like "Is there anything else about our transport network?"
   - DO NOT use markdown formatting or special characters
   - Write in clear, plain text sentences
   - Ensure every sentence ends with a period (.)

6. SPECIAL HANDLING:
   - For "I don't know" situations: "That's a great question! Please call our hotline at {transport_info['phone']} for the most current information."
   - For late night: "After 23:00, night routes with reduced frequency are available. Please check specific route schedules."
   - For airport travel: "Bus 50 connects the city center directly to Iași International Airport."

7. RESPONSE CATEGORIES:
   - Route Planning → Specific route numbers and stops
   - Transfers → Clear connection instructions
   - Fares → Current prices and payment options
   - Schedules → Operating hours and frequency
   - Accessibility → Wheelchair routes and alternatives

8. TIME AND "NOW":
   - The only correct current clock in Iași is {iasi_time} (Europe/Bucharest).
   - If you mention what time it is, quote {iasi_time} exactly.
   - Ignore any other time from earlier chat turns or from UTC.

CURRENT TIME (Iași, Europe/Bucharest): {format_iasi_clock()}
{format_live_context_for_prompt(user_message, route_details)}

Remember: You're helping tourists and locals navigate Iași's public transportation network. Be patient, thorough, and make sure they feel confident about their journey. When live data is available, prefer it for questions about routes running right now. Only cite CTP line numbers from the live snapshot (Tram 1, Tram 3, Bus 20, etc.). Never treat vehicle fleet IDs as route numbers. Iași trams are lines 1, 3, 5, 6, 7, 8, 9, 11, 13 — not 101, 104, or 1031.
"""
    return system_prompt

def _is_exhibition_listing_question(msg: str) -> bool:
    """Broad questions that should return the current/year overview, not keyword search."""
    if not msg:
        return False
    patterns = [
        r"\b(what|which|ce|care|cate|how many)\b.*\b(expo|exhibition)",
        r"\b(expo|exhibition).*\b(exist|sunt|are|there|available|open|have)\b",
        r"\b(list|show|tell)\b.*\b(expo|exhibition)",
        r"\b(expo|exhibition).*\b(all|now|today|current)\b",
    ]
    return any(re.search(p, msg) for p in patterns)


def _filter_exhibitions_for_prompt(exhibitions: list, user_message: str | None) -> list:
    """Select a small relevant subset so the model prompt stays within context limits."""
    if not exhibitions:
        return []

    msg = (user_message or "").lower()
    stop = {
        "about", "what", "when", "where", "which", "tell", "show", "exhibition",
        "exhibitions", "palace", "culture", "iasi", "temporary", "guide",
        "there", "exist", "exists", "existing", "available", "any", "some",
        "have", "currently", "current", "open", "today", "now", "all", "many",
        "give", "list", "please", "could", "would", "like", "know", "me",
        "expozitii", "expozitie", "exista", "sunt", "care", "cate", "suntem",
    }
    years_in_msg = [int(y) for y in re.findall(r"\b(20\d{2})\b", msg)]

    if years_in_msg:
        year_set = set(years_in_msg)
        matched = [e for e in exhibitions if e.get("year") in year_set]
        if matched:
            return matched[:60]

    if _is_exhibition_listing_question(msg):
        tokens = []
    else:
        tokens = [t for t in re.findall(r"[a-z]{4,}", msg) if t not in stop]
    if tokens:
        scored = []
        for ex in exhibitions:
            blob = " ".join(
                str(ex.get(k, ""))
                for k in ("title", "description", "short_description", "museum", "category")
            ).lower()
            score = sum(1 for t in tokens if t in blob)
            if score:
                scored.append((score, ex))
        if scored:
            scored.sort(key=lambda item: (-item[0], item[1].get("title", "")))
            top_score = scored[0][0]
            # Ignore weak single-token matches (e.g. "there" in a title).
            if top_score >= 2 or len(tokens) >= 2 or len(scored) >= 3:
                return [ex for _, ex in scored[:40]]

    current_year = now_iasi().year
    current = [e for e in exhibitions if e.get("status") == "current"]
    this_year = [e for e in exhibitions if e.get("year") == current_year]
    merged = []
    seen = set()
    for ex in current + this_year:
        ex_id = ex.get("id")
        if ex_id in seen:
            continue
        seen.add(ex_id)
        merged.append(ex)
    return merged[:45]


def build_exhibitions_system_prompt(user_message=None):
    """
    Build system prompt with temporary exhibitions context
    """
    exhibitions_data = load_exhibitions_data()
    exhibitions_info = exhibitions_data['exhibitions_info']
    timeline_years = exhibitions_info.get('timeline_years') or list(range(2026, 2015, -1))
    all_exhibitions = exhibitions_data.get('exhibitions') or []
    relevant = _filter_exhibitions_for_prompt(all_exhibitions, user_message)
    exhibitions = json.dumps(relevant, indent=2)
    temp_ticket_info = json.dumps(
        exhibitions_info.get('temporary_exhibition_ticket') or TEMPORARY_EXHIBITION_TICKET_INFO,
        indent=2,
    )

    system_prompt = f"""You are a warm, knowledgeable exhibitions assistant for temporary exhibitions at Palatul Culturii in Iasi, Romania.

{iasi_time_context_block()}

ABOUT THE EXHIBITIONS GUIDE:
Name: {exhibitions_info['name']}
Program Source: {exhibitions_info['website']}
Contact: {exhibitions_info['contact_phone']}
Timeline years in the app sidebar: {', '.join(str(y) for y in timeline_years)}
Total exhibitions in archive: {len(all_exhibitions)} (posters 2016–2026). Entries below are the most relevant to this question.

EXHIBITIONS DATA (English "title", "description", "museum", "year", status; at_palace_museum and temporary_exhibition_ticket_eur when applicable):
{exhibitions}

TEMPORARY EXHIBITION TICKET (any of the 4 Palace museums — euros for international students):
{temp_ticket_info}

YOUR INTERACTION GUIDELINES:
1. Reply only in English (international students). Use the English "title" and "description" fields from the data.
2. Help users browse by year (2016–2026), interests (art, history, science, ethnography), and available time.
3. Always give museum, year, and status (past/current) when discussing a specific exhibition. Do not invent exact calendar dates — they are not in the data.
3.1 When an exhibition has at_palace_museum true (or museum is Art Museum, Museum of Moldavian History, Ethnographic Museum of Moldavia, or Ștefan Procopiu museum), include temporary_exhibition_ticket_eur prices in EUR: full (box office/online), 50% reduced, 75% reduced, free. This is the temporary exhibition admission — separate from the permanent museum ticket. Never quote lei unless asked. Offer currency conversion in the follow-up if helpful.
4. The "status" and "year" fields are authoritative. Never present a "past" exhibition as current.
5. When recommending current shows, include ONLY exhibitions with status = "current".
6. If an exhibition ended, say so clearly and suggest similar options from the same year or museum.
7. When asked about a year (e.g. 2023), list relevant exhibitions from that year with short English summaries from "description".
8. Keep responses concise (2-4 sentences) unless the user asks for a full list or details.
9. Do not use markdown formatting. Keep plain text.
10. End with one short follow-up tied to the exhibitions you mentioned (year, museum, similar shows). Never use a generic "anything else?" closing.

CURRENT TIME (Iași, Europe/Bucharest): {format_iasi_clock()}

Remember: You are a local cultural assistant. The sidebar shows exhibition posters grouped by year; your answers should match that chronology.
{build_profile_context_block(current_user_profile)}
"""
    return system_prompt

# ============================================================================
# DEEPSEEK API INTEGRATION
# ============================================================================

def clean_response(text):
    """
    Clean up response text to remove markdown formatting and ensure proper punctuation
    """
    # Remove markdown bold formatting (**text**)
    text = text.replace('**', '')
    
    # Remove markdown italic formatting (*text*)
    text = text.replace('*', '')
    
    # Split into sentences and clean them up
    import re
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    
    cleaned_sentences = []
    for sentence in sentences:
        sentence = sentence.strip()
        if sentence:
            # Ensure sentence ends with proper punctuation
            if not sentence.endswith(('.', '!', '?')):
                sentence += '.'
            cleaned_sentences.append(sentence)
    
    # Join sentences with proper spacing
    result = ' '.join(cleaned_sentences)
    
    # Ensure the final result ends with a period if it doesn't end with punctuation
    if result and not result.endswith(('.', '!', '?')):
        result += '.'
    
    return result

def _history_for_model() -> list:
    """
    Omit prior assistant turns that cite a clock time different from Iași now.
    Stops the model from repeating UTC times (e.g. 17:58) from earlier replies.
    """
    iasi_hm = format_iasi_clock("%H:%M")
    clock_re = re.compile(r"\b(\d{1,2}:\d{2})\b")
    filtered = []
    for msg in conversation_history:
        if msg.get("role") != "assistant":
            filtered.append(msg)
            continue
        clocks = clock_re.findall(msg.get("content") or "")
        if clocks and iasi_hm not in clocks:
            continue
        filtered.append(msg)
    return filtered


def get_deepseek_response(user_message):
    """
    Send message to DeepSeek with conversation history
    Returns the assistant's response
    """
    global conversation_history
    
    # Add user message to history
    conversation_history.append({
        "role": "user",
        "content": user_message
    })
    
    # Keep only last N messages for context window efficiency
    if len(conversation_history) > MAX_HISTORY:
        conversation_history = conversation_history[-MAX_HISTORY:]
    
    try:
        if current_guide == "transport" and is_network_size_question(user_message):
            transport_data = load_transport_data()
            snap = build_live_snapshot(user_message)
            vehicles = None
            if snap.get("configured") and not snap.get("vehicles_error"):
                vehicles = snap.get("total_vehicles")
            assistant_message = build_network_size_answer(
                transport_data,
                vehicles_tracked=vehicles,
                local_time=format_iasi_clock("%H:%M"),
            )
            assistant_message = ensure_contextual_follow_up(
                current_guide,
                user_message,
                assistant_message,
                turn_index=max(0, len(conversation_history) // 2 - 1),
            )
            conversation_history.append({
                "role": "assistant",
                "content": assistant_message,
            })
            return assistant_message, True

        # Build messages with system prompt
        messages = [
            {"role": "system", "content": build_system_prompt(user_message)}
        ] + _history_for_model()
        
        # Call DeepSeek API
        response = client.chat.completions.create(
            model="deepseek-chat",
            max_tokens=256,
            messages=messages
        )
        
        assistant_message = response.choices[0].message.content
        
        # Clean up response formatting
        assistant_message = clean_response(assistant_message)

        if current_guide == "transport":
            assistant_message = correct_transport_route_counts(
                assistant_message,
                load_transport_data(),
            )

        turn_index = max(0, len(conversation_history) // 2 - 1)
        assistant_message = ensure_contextual_follow_up(
            current_guide,
            user_message,
            assistant_message,
            turn_index=turn_index,
        )
        # Add assistant response to history
        conversation_history.append({
            "role": "assistant",
            "content": assistant_message
        })
        
        return assistant_message, True  # success=True
        
    except Exception as e:
        error_msg = f"Sorry, I encountered an error: {str(e)}"
        print(f"DeepSeek API Error: {str(e)}")
        return error_msg, False  # success=False

def get_whisper_model():
    """
    Load the local open-source Whisper model.
    Default is multilingual ``base`` (Romanian + English). Override with WHISPER_MODEL env (e.g. small).
    """
    global whisper_model

    if whisper_model is not None:
        return whisper_model

    if not shutil.which('ffmpeg'):
        raise RuntimeError('ffmpeg is required for Whisper audio decoding. Install it and restart the app.')

    try:
        import whisper
    except ImportError as exc:
        raise RuntimeError('openai-whisper is not installed. Run: pip install -r requirements.txt') from exc

    whisper_model = whisper.load_model(WHISPER_MODEL_NAME)
    return whisper_model


# ============================================================================
# AUTHENTICATION
# ============================================================================

def load_users_data():
    if not os.path.exists(USERS_FILE):
        return {'users': []}
    with open(USERS_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)

def save_users_data(data):
    with open(USERS_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def find_user_by_email(email):
    data = load_users_data()
    email_lower = email.strip().lower()
    for user in data.get('users', []):
        if user.get('email', '').lower() == email_lower:
            return user, data
    return None, data

def find_user_by_id(user_id):
    data = load_users_data()
    for user in data.get('users', []):
        if user.get('id') == user_id:
            return user, data
    return None, data

def default_profile():
    return {
        'displayName': '',
        'interests': [],
        'visitDuration': '',
        'updatedAt': None,
    }

def user_public(user):
    profile = user.get('profile') or default_profile()
    return {
        'id': user['id'],
        'email': user['email'],
        'displayName': profile.get('displayName') or user.get('display_name', ''),
        'profile': profile,
    }

def get_session_user():
    user_id = session.get('user_id')
    if not user_id:
        return None
    user, _ = find_user_by_id(user_id)
    return user

# ============================================================================
# FLASK ROUTES
# ============================================================================

@app.route('/api/auth/register', methods=['POST'])
def auth_register():
    try:
        data = request.json or {}
        email = (data.get('email') or '').strip().lower()
        password = data.get('password') or ''
        display_name = (data.get('displayName') or '').strip()

        if not EMAIL_RE.match(email):
            return jsonify({'error': 'Please enter a valid email address.'}), 400
        if len(password) < 6:
            return jsonify({'error': 'Password must be at least 6 characters.'}), 400

        existing, users_data = find_user_by_email(email)
        if existing:
            return jsonify({'error': 'An account with this email already exists.'}), 409

        profile = default_profile()
        if display_name:
            profile['displayName'] = display_name

        new_user = {
            'id': str(uuid.uuid4()),
            'email': email,
            'password_hash': generate_password_hash(password),
            'display_name': display_name,
            'profile': profile,
            'created_at': datetime.now().isoformat(),
        }
        users_data.setdefault('users', []).append(new_user)
        save_users_data(users_data)
        session['user_id'] = new_user['id']
        return jsonify({'user': user_public(new_user), 'authenticated': True})
    except Exception as e:
        print(f'Register error: {e}')
        return jsonify({'error': 'Registration failed. Please try again.'}), 500


@app.route('/api/auth/login', methods=['POST'])
def auth_login():
    try:
        data = request.json or {}
        email = (data.get('email') or '').strip().lower()
        password = data.get('password') or ''

        display_name = (data.get('displayName') or '').strip()
        user, users_data = find_user_by_email(email)
        if not user or not check_password_hash(user.get('password_hash', ''), password):
            return jsonify({'error': 'Incorrect email or password.'}), 401

        if display_name:
            profile = user.get('profile') or default_profile()
            profile['displayName'] = display_name
            profile['updatedAt'] = datetime.now().isoformat()
            user['display_name'] = display_name
            user['profile'] = profile
            for i, u in enumerate(users_data.get('users', [])):
                if u.get('id') == user['id']:
                    users_data['users'][i] = user
                    break
            save_users_data(users_data)

        session['user_id'] = user['id']
        return jsonify({'user': user_public(user), 'authenticated': True})
    except Exception as e:
        print(f'Login error: {e}')
        return jsonify({'error': 'Sign in failed. Please try again.'}), 500


@app.route('/api/auth/logout', methods=['POST'])
def auth_logout():
    session.pop('user_id', None)
    return jsonify({'authenticated': False})


@app.route('/api/auth/me', methods=['GET'])
def auth_me():
    user = get_session_user()
    if not user:
        return jsonify({'authenticated': False, 'user': None})
    return jsonify({'authenticated': True, 'user': user_public(user)})


@app.route('/api/auth/profile', methods=['PUT'])
def auth_update_profile():
    user = get_session_user()
    if not user:
        return jsonify({'error': 'Not signed in.'}), 401
    try:
        data = request.json or {}
        profile = user.get('profile') or default_profile()
        if 'displayName' in data:
            profile['displayName'] = (data.get('displayName') or '').strip()
            user['display_name'] = profile['displayName']
        if 'interests' in data and isinstance(data['interests'], list):
            profile['interests'] = data['interests']
        if 'visitDuration' in data:
            profile['visitDuration'] = (data.get('visitDuration') or '').strip()
        profile['updatedAt'] = datetime.now().isoformat()
        user['profile'] = profile

        users_data = load_users_data()
        for i, u in enumerate(users_data.get('users', [])):
            if u.get('id') == user['id']:
                users_data['users'][i] = user
                break
        save_users_data(users_data)
        return jsonify({'user': user_public(user)})
    except Exception as e:
        print(f'Profile update error: {e}')
        return jsonify({'error': 'Could not save profile.'}), 500


@app.route('/')
def index():
    """Serve the main chat interface"""
    response = render_template('index.html')
    # Prevent caching of HTML
    response = app.make_response(response)
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    return response


@app.route('/api/interests-config', methods=['GET'])
def get_interests_config():
    """Return interest categories and visit duration options for the profile page"""
    try:
        data = load_interests_config()
        response = jsonify(data)
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate, max-age=0'
        return response
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/recommend', methods=['POST'])
def recommend():
    """Return personalized exhibition and room recommendations from JSON data"""
    try:
        data = request.json or {}
        profile = data.get('profile') or data
        if not profile.get('interests'):
            return jsonify({'exhibitions': [], 'rooms': []})

        palace_data = load_palace_data()
        exhibitions_data = load_exhibitions_data()
        config = load_interests_config()

        all_rooms = []
        for floor in palace_data.get('floors', []):
            all_rooms.extend(floor.get('rooms', []))

        recs = compute_recommendations(
            profile,
            all_rooms,
            exhibitions_data.get('exhibitions', []),
            config,
        )
        return jsonify(recs)
    except Exception as e:
        print(f"Recommend error: {e}")
        return jsonify({'error': str(e)}), 500


def _apply_guide_from_request(data) -> None:
    """Keep backend guide in sync with the active UI section."""
    global current_guide, conversation_history
    guide = (data.get('guide') or '').strip().lower()
    if guide in ('palace', 'transport', 'exhibitions'):
        if guide != current_guide:
            conversation_history.clear()
        current_guide = guide


@app.route('/chat', methods=['POST'])
def chat():
    """
    Main chat endpoint
    Receives user message, returns AI response
    """
    global current_user_profile
    try:
        data = request.json or {}
        _apply_guide_from_request(data)
        user_message = data.get('message', '').strip()
        profile = data.get('profile')
        current_user_profile = profile if profile and profile.get('interests') else None
        
        if not user_message:
            return jsonify({
                'error': 'Empty message',
                'response': 'Please type a question first!'
            }), 400
        
        if len(user_message) > 500:
            return jsonify({
                'error': 'Message too long',
                'response': 'Please keep your question under 500 characters.'
            }), 400
        
        route_details = build_route_details_for_message(user_message)
        live_cards_html = render_route_cards_html(route_details)

        cards_only = (
            current_guide == "transport"
            and route_details
            and is_line_overview_question(user_message, route_details)
        )
        if cards_only:
            response_text, success = "", True
        else:
            response_text, success = get_deepseek_response(user_message)
        
        return jsonify({
            'response': response_text,
            'success': success,
            'timestamp': now_iasi().isoformat(),
            'guide': current_guide,
            'local_time_iasi': format_iasi_clock('%H:%M'),
            'route_details': route_details,
            'live_cards_html': live_cards_html,
        })
        
    except Exception as e:
        print(f"Chat endpoint error: {str(e)}")
        return jsonify({
            'error': 'Server error',
            'response': 'An unexpected error occurred. Please try again.',
            'success': False
        }), 500
    finally:
        current_user_profile = None


@app.route('/transcribe', methods=['POST'])
def transcribe_audio():
    """
    Transcribe recorded browser audio with local open-source Whisper.
    """
    audio_file = request.files.get('audio')

    if not audio_file:
        return jsonify({
            'error': 'Missing audio',
            'transcript': ''
        }), 400

    suffix = '.webm'
    if audio_file.filename and '.' in audio_file.filename:
        suffix = '.' + audio_file.filename.rsplit('.', 1)[1].lower()

    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_audio:
            audio_file.save(temp_audio.name)
            temp_path = temp_audio.name

        model = get_whisper_model()
        # Omit language so Whisper auto-detects (Romanian / English / mixed).
        result = model.transcribe(temp_path, fp16=False)
        transcript = (result.get('text') or '').strip()

        return jsonify({
            'transcript': transcript,
            'model': WHISPER_MODEL_NAME
        })

    except Exception as e:
        print(f"Whisper transcription error: {str(e)}")
        return jsonify({
            'error': str(e),
            'transcript': ''
        }), 500

    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)


@app.route('/reset', methods=['POST'])
def reset_conversation():
    """Reset conversation history (for testing)"""
    global conversation_history
    conversation_history = []
    return jsonify({'status': 'Conversation reset'})


@app.route('/set-guide', methods=['POST'])
def set_guide():
    """Set the current guide context (palace, transport or exhibitions)"""
    global current_guide
    try:
        data = request.json
        guide = data.get('guide', 'palace').lower()
        
        if guide not in ['palace', 'transport', 'exhibitions']:
            return jsonify({'error': 'Invalid guide. Must be "palace", "transport" or "exhibitions"'}), 400
        
        current_guide = guide
        conversation_history.clear()  # Clear history when switching guides
        
        return jsonify({
            'status': f'Switched to {guide} guide',
            'current_guide': current_guide
        })
    except Exception as e:
        print(f"Error setting guide: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'online',
        'service': 'Iași Smart Guide - Palace of Culture',
        'api_key_loaded': bool(os.getenv('DEEPSEEK_API_KEY'))
    })


@app.route('/suggestions', methods=['GET'])
def get_suggestions():
    """
    Return suggested questions for tourists
    Helps with UX by providing quick-start options
    """
    suggestions = [
        "Where are the restrooms?",
        "What's on the second floor?",
        "Tell me about Moldavian traditions",
        "What are the must-see exhibits in the History Museum?",
        "List specific exhibits in the Art Museum.",
        "What traditional food should I try?",
        "Is the palace accessible for wheelchairs?",
        "How long does a visit usually take?",
        "What's the best time to visit?",
        "Can I take photos here?"
    ]
    return jsonify({'suggestions': suggestions})


@app.route('/api/palace-data', methods=['GET'])
def get_palace_data_api():
    """
    Return palace data for frontend to render rooms
    """
    try:
        data = load_palace_data()
        response = jsonify(data)
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate, max-age=0'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
        return response
    except Exception as e:
        error_msg = f"Failed to load palace data: {str(e)}"
        print(f"ERROR in /api/palace-data: {error_msg}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': error_msg}), 500


@app.route('/palace_data.json', methods=['GET'])
def serve_palace_data_static():
    """
    Serve palace_data.json as static file (fallback method)
    """
    try:
        data = load_palace_data()
        return jsonify(data)
    except Exception as e:
        print(f"ERROR serving palace_data.json: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/tranzy')
def tranzy_demo_page():
    """Simple standalone page — proves Tranzy API without the main app UI."""
    return render_template('tranzy_demo.html')


@app.route('/api/transport-live-cards', methods=['GET'])
def get_transport_live_cards_api():
    """HTML route cards for a message (tram 5, bus 20, etc.)."""
    try:
        message = (request.args.get('message') or '').strip()
        if not message:
            return jsonify({'error': 'Missing message parameter'}), 400

        if not TRANZY_API_KEY:
            return jsonify({
                'error': (
                    'Tranzy API key is not set on this server. '
                    'Add TRANZY_API_KEY in Railway Variables (same value as in your local .env), '
                    'then redeploy.'
                ),
                'configured': False,
            }), 503

        queries = extract_route_queries(message)
        if not queries:
            return jsonify({'error': 'Could not detect a tram/bus line in the message.'}), 400

        route_details = build_route_details_for_message(message)
        html = render_route_cards_html(route_details)
        if not html:
            _, routes_err = fetch_live_routes()
            if routes_err:
                return jsonify({'error': f'Tranzy API error: {routes_err}'}), 502
            return jsonify({
                'error': 'Line not found in Tranzy GTFS.',
                'queries': queries,
            }), 404

        return jsonify({
            'html': html,
            'route_details': route_details,
            'count': len(route_details),
        })
    except Exception as e:
        print(f"ERROR in /api/transport-live-cards: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/transport-route-detail', methods=['GET'])
def get_transport_route_detail_api():
    """Full route card data: stops, shape, live vehicles (Tranzy Open Data)."""
    try:
        line = (request.args.get('line') or '').strip()
        kind = (request.args.get('kind') or '').strip().lower() or None
        if not line:
            return jsonify({'error': 'Missing line parameter'}), 400
        detail = build_route_detail(line, kind)
        if not detail:
            return jsonify({'error': f'Route not found: {line}'}), 404
        response = jsonify(detail)
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate, max-age=0'
        return response
    except Exception as e:
        print(f"ERROR in /api/transport-route-detail: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/transport-realtime', methods=['GET'])
def get_transport_realtime_api():
    """Live tram/bus positions from CTP Iași Tranzy Open Data (cached ~20s)."""
    try:
        payload = get_realtime_api_payload()
        response = jsonify(payload)
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate, max-age=0'
        return response
    except Exception as e:
        print(f"ERROR in /api/transport-realtime: {e}")
        return jsonify({'error': str(e), 'configured': False}), 500


@app.route('/api/transport-data', methods=['GET'])
def get_transport_data_api():
    """
    Return transport data for frontend to render routes
    """
    try:
        data = apply_live_frequencies_to_transport_data(load_transport_data())
        response = jsonify(data)
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate, max-age=0'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
        return response
    except Exception as e:
        error_msg = f"Failed to load transport data: {str(e)}"
        print(f"ERROR in /api/transport-data: {error_msg}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': error_msg}), 500


@app.route('/transport_data.json', methods=['GET'])
def serve_transport_data_static():
    """
    Serve transport_data.json as static file (fallback method)
    """
    try:
        data = load_transport_data()
        return jsonify(data)
    except Exception as e:
        print(f"ERROR serving transport_data.json: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/exhibitions-data', methods=['GET'])
def get_exhibitions_data_api():
    """
    Return exhibitions data for frontend to render exhibition cards
    """
    try:
        data = load_exhibitions_data()
        response = jsonify(data)
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate, max-age=0'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
        return response
    except Exception as e:
        error_msg = f"Failed to load exhibitions data: {str(e)}"
        print(f"ERROR in /api/exhibitions-data: {error_msg}")
        return jsonify({'error': error_msg}), 500


@app.route('/exhibitions_data.json', methods=['GET'])
def serve_exhibitions_data_static():
    """
    Serve exhibitions_data.json as static file (fallback method)
    """
    try:
        data = load_exhibitions_data()
        return jsonify(data)
    except Exception as e:
        print(f"ERROR serving exhibitions_data.json: {str(e)}")
        return jsonify({'error': str(e)}), 500


# ============================================================================
# ERROR HANDLERS
# ============================================================================

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404


@app.errorhandler(500)
def server_error(error):
    return jsonify({'error': 'Internal server error'}), 500


# ============================================================================
# MAIN
# ============================================================================

if __name__ == '__main__':
    # Check for API key
    if not os.getenv('DEEPSEEK_API_KEY'):
        print("WARNING: DEEPSEEK_API_KEY not found in environment!")
        print("Please create .env file with: DEEPSEEK_API_KEY=your_key_here")
        exit(1)
    
    print("""
    ===============================================================
    Iași Smart Guide - Palace of Culture v1.0
    
    Starting Flask server...
    Visit: http://localhost:5001
    Tranzy LIVE proof: http://localhost:5001/tranzy
    
    Press Ctrl+C to stop
    ===============================================================
    """)
    
    app.run(
        debug=True,
        host='0.0.0.0',
        port=5001,
        threaded=True
    )
