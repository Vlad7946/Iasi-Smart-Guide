/**
 * Interest-based recommendations for palace rooms and temporary exhibitions
 */

let interestsConfig = null;

export async function loadInterestsConfig() {
    if (interestsConfig) return interestsConfig;
    try {
        const res = await fetch(`/api/interests-config?t=${Date.now()}`, { cache: 'no-store' });
        if (!res.ok) throw new Error('Failed to load interests config');
        interestsConfig = await res.json();
        return interestsConfig;
    } catch (err) {
        console.error(err);
        return null;
    }
}

function normalizeText(text) {
    return (text || '')
        .toString()
        .toLowerCase()
        .normalize('NFD')
        .replace(/[\u0300-\u036f]/g, '')
        .replace(/[^a-z0-9]+/g, ' ')
        .trim();
}

function getInterestDefs(config, selectedIds) {
    const all = config?.interests || [];
    if (!selectedIds?.length) return [];
    return all.filter(i => selectedIds.includes(i.id));
}

function getMaxItems(config, visitDurationId) {
    const durations = config?.visit_durations || [];
    const match = durations.find(d => d.id === visitDurationId);
    return match?.max_items ?? 5;
}

function scoreExhibition(exhibition, interestDefs) {
    let score = 0;
    const tags = exhibition.tags || [];
    const blob = normalizeText([
        exhibition.title,
        exhibition.short_description,
        exhibition.museum,
        exhibition.category,
        ...tags
    ].join(' '));

    for (const interest of interestDefs) {
        if (tags.includes(interest.id)) score += 4;
        if ((interest.categories || []).includes(exhibition.category)) score += 3;
        for (const kw of interest.keywords || []) {
            if (blob.includes(normalizeText(kw))) score += 1;
        }
    }

    if (score > 0) {
        if (exhibition.status === 'current') score += 5;
        else if (exhibition.status === 'future') score += 2;
    }

    return score;
}

function scoreRoom(room, interestDefs) {
    let score = 0;
    const blob = normalizeText([
        room.name,
        room.description,
        room.type,
        ...(room.highlights || [])
    ].join(' '));

    for (const interest of interestDefs) {
        if ((interest.room_ids || []).includes(room.id)) score += 5;
        for (const kw of interest.keywords || []) {
            if (blob.includes(normalizeText(kw))) score += 1;
        }
    }

    return score;
}

function withReason(item, interestDefs, type) {
    const matched = [];
    for (const interest of interestDefs) {
        if (type === 'room' && (interest.room_ids || []).includes(item.id)) {
            matched.push(interest.label);
        } else if (type === 'exhibition') {
            const tags = item.tags || [];
            if (tags.includes(interest.id) || (interest.categories || []).includes(item.category)) {
                matched.push(interest.label);
            }
        }
    }
    const unique = [...new Set(matched)];
    return {
        ...item,
        matchReason: unique.length
            ? `Matched for: ${unique.join(', ')}`
            : 'Recommended based on your profile'
    };
}

export function recommendExhibitions(exhibitions, profile, config) {
    const interestDefs = getInterestDefs(config, profile.interests);
    if (!interestDefs.length) return [];

    const maxItems = getMaxItems(config, profile.visitDuration);
    const preferCurrent = exhibitions.filter(e => e.status === 'current' || e.status === 'future');

    return preferCurrent
        .map(ex => ({ ex, score: scoreExhibition(ex, interestDefs) }))
        .filter(({ score }) => score > 0)
        .sort((a, b) => b.score - a.score)
        .slice(0, maxItems)
        .map(({ ex }) => withReason(ex, interestDefs, 'exhibition'));
}

export function recommendRooms(rooms, profile, config) {
    const interestDefs = getInterestDefs(config, profile.interests);
    if (!interestDefs.length) return [];

    const maxItems = getMaxItems(config, profile.visitDuration);

    return rooms
        .map(room => ({ room, score: scoreRoom(room, interestDefs) }))
        .filter(({ score }) => score > 0)
        .sort((a, b) => b.score - a.score)
        .slice(0, maxItems)
        .map(({ room }) => withReason(room, interestDefs, 'room'));
}

export async function fetchRecommendations(profile, rooms, exhibitions) {
    const config = await loadInterestsConfig();
    if (!config || !profile?.interests?.length) {
        return { exhibitions: [], rooms: [], config };
    }

    try {
        const res = await fetch('/api/recommend', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ profile })
        });
        if (res.ok) {
            const data = await res.json();
            return {
                exhibitions: data.exhibitions || [],
                rooms: data.rooms || [],
                config
            };
        }
    } catch (err) {
        console.warn('Server recommendations unavailable, using client scoring', err);
    }

    return {
        exhibitions: recommendExhibitions(exhibitions, profile, config),
        rooms: recommendRooms(rooms, profile, config),
        config
    };
}
