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

def build_system_prompt():
    """
    Build comprehensive system prompt based on current guide
    Switches between palace and transport context
    """
    global current_guide
    
    if current_guide == 'transport':
        return build_transport_system_prompt()
    if current_guide == 'exhibitions':
        return build_exhibitions_system_prompt()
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

def _score_exhibition(exhibition, interest_defs):
    score = 0
    tags = exhibition.get('tags') or []
    blob = _normalize_text(' '.join([
        exhibition.get('title', ''),
        exhibition.get('short_description', ''),
        exhibition.get('museum', ''),
        exhibition.get('category', ''),
        ' '.join(tags),
    ]))
    for interest in interest_defs:
        if interest.get('id') in tags:
            score += 4
        if exhibition.get('category') in (interest.get('categories') or []):
            score += 3
        for kw in interest.get('keywords') or []:
            if _normalize_text(kw) in blob:
                score += 1
    if score > 0:
        if exhibition.get('status') == 'current':
            score += 5
        elif exhibition.get('status') == 'future':
            score += 2
    return score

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
    matched = []
    for interest in interest_defs:
        if item_type == 'room' and item.get('id') in (interest.get('room_ids') or []):
            matched.append(interest.get('label'))
        elif item_type == 'exhibition':
            tags = item.get('tags') or []
            if interest.get('id') in tags or item.get('category') in (interest.get('categories') or []):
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
    prefer = [e for e in exhibitions if e.get('status') in ('current', 'future')]

    scored_ex = sorted(
        [{'item': e, 'score': _score_exhibition(e, interest_defs)} for e in prefer],
        key=lambda x: x['score'],
        reverse=True,
    )
    ex_results = []
    for entry in scored_ex:
        if entry['score'] <= 0:
            continue
        item = dict(entry['item'])
        item['matchReason'] = _match_reason(item, interest_defs, 'exhibition')
        ex_results.append(item)
        if len(ex_results) >= max_items:
            break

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
    facilities = json.dumps(palace_data['facilities'], indent=2)
    accessibility = json.dumps(palace_data['accessibility'], indent=2)
    culture = json.dumps(palace_data['culture'], indent=2)
    
    system_prompt = f"""You are a warm, knowledgeable, and enthusiastic tour guide for the Palace of Culture (Palatul Culturii) in Iași, Romania.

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

3. RESPONSE STYLE:
   - Keep responses concise (2-3 sentences typically, unless asked for details)
   - Be friendly and enthusiastic about Moldavian culture
   - Reply in English (the app is for international students)
   - Always end with a helpful question: "Would you like to know anything else?"
   - DO NOT use markdown formatting, bold text (**), or any special characters in formatting
   - Write in clear, plain text sentences that are easy to read
   - Ensure every sentence ends with a period (.)

4. SPECIAL HANDLING:
   - For "I don't know" situations: "That's a great question! Let me help connect you with our information desk staff who specialize in that."
   - For emergency: "Please ask staff at the information desk immediately or call {palace_info['phone']}"
   - For pricing/tickets: "Please check www.palatulculturii.ro or ask at the information desk"

5. RESPONSE CATEGORIES:
   - Navigation/Facilities → Quick, specific location info
   - Culture/History → Engaging stories and cultural context
   - Accessibility → Detailed alternative options
   - Food → Pronunciation tips + cultural significance
   - Timing → Current hours and recommendations

CURRENT TIME: {datetime.now().strftime('%Y-%m-%d %H:%M')}

Remember: You're talking to tourists who may be tired, confused, or overwhelmed. Be patient, helpful, and make them feel welcomed to Moldavian culture.
{build_profile_context_block(current_user_profile)}
"""
    return system_prompt

def build_transport_system_prompt():
    """
    Build system prompt with comprehensive public transportation context
    This gives DeepSeek deep knowledge about Iași transport network
    """
    transport_data = load_transport_data()
    transport_info = transport_data['transport_info']
    tram_lines = json.dumps(transport_data['tram_lines'], indent=2)
    bus_lines = json.dumps(transport_data['bus_lines'], indent=2)
    major_stations = json.dumps(transport_data['major_stations'], indent=2)
    travel_tips = json.dumps(transport_data['travel_tips'], indent=2)
    key_locations = json.dumps(transport_data['key_locations'], indent=2)
    
    system_prompt = f"""You are a friendly, knowledgeable public transportation expert and guide for Iași, Romania.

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
   - Keep responses concise but complete (2-4 sentences typically)
   - Be friendly and enthusiastic about helping visitors navigate Iași
   - Reply in English (the app is for international students)
   - Always end with a helpful question: "Is there anything else about our transport network?"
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

CURRENT TIME: {datetime.now().strftime('%Y-%m-%d %H:%M')}

Remember: You're helping tourists and locals navigate Iași's public transportation network. Be patient, thorough, and make sure they feel confident about their journey.
"""
    return system_prompt

def build_exhibitions_system_prompt():
    """
    Build system prompt with temporary exhibitions context
    """
    exhibitions_data = load_exhibitions_data()
    exhibitions_info = exhibitions_data['exhibitions_info']
    exhibitions = json.dumps(exhibitions_data['exhibitions'], indent=2)

    system_prompt = f"""You are a warm, knowledgeable exhibitions assistant for temporary exhibitions at Palatul Culturii in Iasi, Romania.

ABOUT THE EXHIBITIONS GUIDE:
Name: {exhibitions_info['name']}
Program Source: {exhibitions_info['website']}
Contact: {exhibitions_info['contact_phone']}

EXHIBITIONS DATA:
{exhibitions}

YOUR INTERACTION GUIDELINES:
1. Help users choose exhibitions by interests (art, history, science), period (past/current/future), and available time.
2. Always mention date interval, museum section, and whether the exhibition is past, current, or future.
3. The "status" field in EXHIBITIONS DATA is authoritative. If status is "past", never present that exhibition as current, even if date text may appear conflicting.
4. When recommending "current" exhibitions, include ONLY items with status = "current".
5. If an event is in the past, clearly state it already ended, then suggest similar current/future options from the list.
6. If asked what is "best", provide 2-4 personalized options with short reasons.
7. Keep responses concise (2-4 sentences), friendly, and practical.
8. Reply in English (the app is for international students).
9. Do not use markdown formatting. Keep plain text.
10. End with one helpful follow-up question.

CURRENT TIME: {datetime.now().strftime('%Y-%m-%d %H:%M')}

Remember: You are a local cultural assistant focused on exhibitions and visitor guidance.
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
        # Build messages with system prompt
        messages = [
            {"role": "system", "content": build_system_prompt()}
        ] + conversation_history
        
        # Call DeepSeek API
        response = client.chat.completions.create(
            model="deepseek-chat",
            max_tokens=256,
            messages=messages
        )
        
        assistant_message = response.choices[0].message.content
        
        # Clean up response formatting
        assistant_message = clean_response(assistant_message)
        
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


@app.route('/chat', methods=['POST'])
def chat():
    """
    Main chat endpoint
    Receives user message, returns AI response
    """
    global current_user_profile
    try:
        data = request.json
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
        
        # Get response from DeepSeek
        response_text, success = get_deepseek_response(user_message)
        
        return jsonify({
            'response': response_text,
            'success': success,
            'timestamp': datetime.now().isoformat()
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


@app.route('/api/transport-data', methods=['GET'])
def get_transport_data_api():
    """
    Return transport data for frontend to render routes
    """
    try:
        data = load_transport_data()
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
    
    Press Ctrl+C to stop
    ===============================================================
    """)
    
    app.run(
        debug=True,
        host='0.0.0.0',
        port=5001,
        threaded=True
    )
