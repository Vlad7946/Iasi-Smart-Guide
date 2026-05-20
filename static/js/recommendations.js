/**
 * Interest-based recommendations for palace rooms and temporary exhibitions
 */

let interestsConfig = null;

const ROMAN_EMPIRE_BLOCK = /\b(romanian|romania|romaneasca|romanesti|creative week|sculptors month)\b/;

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

function keywordInBlob(keyword, blob) {
    const nkw = normalizeText(keyword);
    if (!nkw) return false;
    if (nkw.includes(' ')) return blob.includes(nkw);
    return new RegExp(`\\b${nkw.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\b`).test(blob);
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

function exhibitionMatchTags(exhibition) {
    const tags = [...(exhibition.tags || [])];
    for (const id of exhibition.interests || []) {
        if (!tags.includes(id)) tags.push(id);
    }
    for (const id of exhibition.topic_ids || []) {
        if (!tags.includes(id)) tags.push(id);
    }
    return tags;
}

function directInterestScore(iid, exhibition, topicIds, tags, primary, interestIds, blob, interest) {
    if (iid === 'roman_empire' && ROMAN_EMPIRE_BLOCK.test(blob) && !topicIds.has('roman_empire') && !primary.has('roman_empire')) {
        return 0;
    }
    let score = 0;
    if (primary.has(iid)) score += 22;
    else if (topicIds.has(iid)) score += 14;
    else if (tags.has(iid) && interestIds.has(iid)) score += 10;
    else if (tags.has(iid)) score += 4;
    for (const kw of interest.keywords || []) {
        if (keywordInBlob(kw, blob)) score += 2;
    }
    return score;
}

function scoreExhibition(exhibition, interestDefs) {
    if (!interestDefs.length) return 0;

    const topicIds = new Set(exhibition.topic_ids || []);
    const tags = new Set(exhibitionMatchTags(exhibition));
    const primary = new Set(exhibition.primary_interests || []);
    const interestIds = new Set(exhibition.interests || []);
    const blob = normalizeText([
        exhibition.title,
        exhibition.short_description,
        exhibition.museum,
        exhibition.category,
        ...(exhibition.topics || []),
        ...(exhibition.topic_ids || [])
    ].join(' '));

    let score = 0;
    let directBest = 0;
    for (const interest of interestDefs) {
        const direct = directInterestScore(
            interest.id, exhibition, topicIds, tags, primary, interestIds, blob, interest
        );
        directBest = Math.max(directBest, direct);
        score += direct;
        if ((interest.categories || []).includes(exhibition.category)) score += 1;
    }

    if (directBest < 8) return 0;

    if (exhibition.status === 'current') score += 5;
    else if (exhibition.status === 'future') score += 2;
    else if (exhibition.status === 'past') score += 1;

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
            if (keywordInBlob(kw, blob)) score += 1;
        }
    }

    return score;
}

function withReason(item, interestDefs, type) {
    const matched = [];
    if (type === 'exhibition') {
        const topicIds = new Set(item.topic_ids || []);
        const primary = new Set(item.primary_interests || []);
        const tags = new Set(exhibitionMatchTags(item));
        for (const interest of interestDefs) {
            const iid = interest.id;
            if (primary.has(iid) || topicIds.has(iid) || tags.has(iid)) {
                matched.push(interest.label);
            }
        }
    } else {
        for (const interest of interestDefs) {
            if ((interest.room_ids || []).includes(item.id)) {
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

function recommendationTarget(maxItems, numInterests) {
    if (numInterests <= 1) return maxItems;
    return Math.min(12, Math.max(maxItems, numInterests));
}

function pickExhibitionsDiverse(exhibitions, interestDefs, maxItems) {
    const target = recommendationTarget(maxItems, interestDefs.length);
    const usedIds = new Set();
    const results = [];

    const perInterest = [];
    for (const interest of interestDefs) {
        let bestScore = 0;
        let bestEx = null;
        for (const ex of exhibitions) {
            if (usedIds.has(ex.id)) continue;
            const sc = scoreExhibitionForInterest(ex, interest);
            if (sc > bestScore) {
                bestScore = sc;
                bestEx = ex;
            }
        }
        if (bestEx) {
            perInterest.push({
                score: bestScore,
                isCurrent: bestEx.status === 'current' || bestEx.status === 'future',
                ex: bestEx
            });
        }
    }

    perInterest.sort((a, b) => (b.isCurrent - a.isCurrent) || (b.score - a.score));
    for (const { ex } of perInterest) {
        if (usedIds.has(ex.id)) continue;
        usedIds.add(ex.id);
        results.push(withReason(ex, interestDefs, 'exhibition'));
    }

    if (results.length < target) {
        const scored = exhibitions
            .filter(ex => !usedIds.has(ex.id))
            .map(ex => ({ ex, score: scoreExhibition(ex, interestDefs) }))
            .filter(({ score }) => score > 0)
            .sort((a, b) => b.score - a.score);

        for (const { ex } of scored) {
            if (usedIds.has(ex.id)) continue;
            usedIds.add(ex.id);
            results.push(withReason(ex, interestDefs, 'exhibition'));
            if (results.length >= target) break;
        }
    }

    return results.slice(0, target);
}

function scoreExhibitionForInterest(exhibition, interest) {
    const topicIds = new Set(exhibition.topic_ids || []);
    const tags = new Set(exhibitionMatchTags(exhibition));
    const primary = new Set(exhibition.primary_interests || []);
    const interestIds = new Set(exhibition.interests || []);
    const blob = normalizeText([
        exhibition.title,
        exhibition.short_description,
        exhibition.museum,
        exhibition.category,
        ...(exhibition.topics || []),
        ...(exhibition.topic_ids || [])
    ].join(' '));

    let score = directInterestScore(
        interest.id, exhibition, topicIds, tags, primary, interestIds, blob, interest
    );
    if (score < 8) return 0;
    if (exhibition.status === 'current') score += 5;
    else if (exhibition.status === 'future') score += 2;
    else if (exhibition.status === 'past') score += 1;
    return score;
}

export function recommendExhibitions(exhibitions, profile, config) {
    const interestDefs = getInterestDefs(config, profile.interests);
    if (!interestDefs.length) return [];

    const maxItems = getMaxItems(config, profile.visitDuration);
    if (interestDefs.length <= 1) {
        const scored = exhibitions
            .map(ex => ({ ex, score: scoreExhibition(ex, interestDefs) }))
            .filter(({ score }) => score > 0)
            .sort((a, b) => b.score - a.score);
        const current = scored.filter(({ ex }) => ex.status === 'current' || ex.status === 'future');
        const pastStrong = scored.filter(({ ex, score }) => ex.status === 'past' && score >= 12);
        const pool = [...current, ...pastStrong.filter(p => !current.includes(p))];
        const use = pool.length ? pool : scored;
        return use.slice(0, maxItems).map(({ ex }) => withReason(ex, interestDefs, 'exhibition'));
    }

    return pickExhibitionsDiverse(exhibitions, interestDefs, maxItems);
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
