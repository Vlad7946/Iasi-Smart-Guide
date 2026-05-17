/**
 * Palace Data Loader - Simple & Clean
 */

let palaceData = null;
let allRooms = [];

export async function loadPalaceData() {
    try {
        const timestamp = Date.now();
        let response = await fetch(`/api/palace-data?t=${timestamp}`, {
            method: 'GET',
            cache: 'no-store'
        });
        if (!response.ok) {
            response = await fetch(`/palace_data.json?t=${timestamp}`, {
                method: 'GET',
                cache: 'no-store'
            });
        }
        if (!response.ok) {
            throw new Error(`Failed to load palace data`);
        }
        palaceData = await response.json();
        allRooms = [];

        const floors = palaceData.floors || palaceData.palace_info?.floors;

        if (floors && Array.isArray(floors)) {
            allRooms = [];
            floors.forEach(floor => {
                if (floor.rooms && Array.isArray(floor.rooms)) {
                    allRooms.push(...floor.rooms);
                }
            });
        }
        console.log("✓ rooms loaded:", allRooms.length);
        return { palaceData, allRooms };
    } catch (error) {
        console.error(error);
        return null;
    }
}
export function getRoomsByType(type) {
    if (type === 'all') return allRooms;
    return allRooms.filter(room => room.type === type);
}

export function searchRooms(query) {
    const lowerQuery = query.toLowerCase();
    return allRooms.filter(room => 
        room.name.toLowerCase().includes(lowerQuery) ||
        (room.description && room.description.toLowerCase().includes(lowerQuery))
    );
}

export function getRoomById(id) {
    return allRooms.find(room => room.id === id);
}

/**
 * Transport Data Loader - Routes for Trams and Buses
 */

let transportData = null;
let allRoutes = [];
let exhibitionsData = null;
let allExhibitions = [];

export async function loadTransportData() {
    try {
        const timestamp = Date.now();
        let response = await fetch(`/api/transport-data?t=${timestamp}`, {
            method: 'GET',
            cache: 'no-store'
        });
        if (!response.ok) {
            response = await fetch(`/transport_data.json?t=${timestamp}`, {
                method: 'GET',
                cache: 'no-store'
            });
        }
        if (!response.ok) {
            throw new Error(`Failed to load transport data`);
        }
        transportData = await response.json();
        allRoutes = [];

        // Load tram lines
        if (transportData.tram_lines && Array.isArray(transportData.tram_lines)) {
            transportData.tram_lines.forEach(tram => {
                allRoutes.push({
                    ...tram,
                    id: tram.id,
                    number: tram.number,
                    name: tram.name,
                    routeShape: tram.type,
                    type: "tram"
                });
            });
        }

        // Load bus lines
        if (transportData.bus_lines && Array.isArray(transportData.bus_lines)) {
            transportData.bus_lines.forEach(bus => {
                allRoutes.push({
                    ...bus,
                    id: bus.id,
                    number: bus.number,
                    name: bus.name,
                    routeShape: bus.type,
                    type: "bus"
                });
            });
        }

        console.log("✓ routes loaded:", allRoutes.length);
        return { transportData, allRoutes };
    } catch (error) {
        console.error(error);
        return null;
    }
}

export function getRoutesByType(type) {
    if (type === 'all') return allRoutes;
    return allRoutes.filter(route => route.type === type);
}

export function searchRoutes(query) {
    const lowerQuery = query.toLowerCase();
    return allRoutes.filter(route => 
        route.number.toString().includes(lowerQuery) ||
        route.name.toLowerCase().includes(lowerQuery) ||
        (route.route && route.route.toLowerCase().includes(lowerQuery))
    );
}

export function getRouteById(id) {
    return allRoutes.find(route => route.id === id);
}

/**
 * Exhibitions Data Loader - Temporary exhibitions at Palace of Culture
 */
export async function loadExhibitionsData() {
    try {
        const timestamp = Date.now();
        let response = await fetch(`/api/exhibitions-data?t=${timestamp}`, {
            method: 'GET',
            cache: 'no-store'
        });

        if (!response.ok) {
            response = await fetch(`/exhibitions_data.json?t=${timestamp}`, {
                method: 'GET',
                cache: 'no-store'
            });
        }

        if (!response.ok) {
            throw new Error('Failed to load exhibitions data');
        }

        exhibitionsData = await response.json();
        allExhibitions = Array.isArray(exhibitionsData.exhibitions) ? exhibitionsData.exhibitions : [];
        console.log('✓ exhibitions loaded:', allExhibitions.length);
        return { exhibitionsData, allExhibitions };
    } catch (error) {
        console.error(error);
        return null;
    }
}

export function getExhibitionsByFilter(filter) {
    if (filter === 'all') return allExhibitions;
    if (filter === 'past' || filter === 'current' || filter === 'future') {
        return allExhibitions.filter(exhibition => exhibition.status === filter);
    }
    return allExhibitions.filter(exhibition => exhibition.category === filter);
}

export function searchExhibitions(query) {
    const lowerQuery = query.toLowerCase();
    return allExhibitions.filter(exhibition =>
        exhibition.title.toLowerCase().includes(lowerQuery) ||
        exhibition.museum.toLowerCase().includes(lowerQuery) ||
        (exhibition.short_description && exhibition.short_description.toLowerCase().includes(lowerQuery))
    );
}

export function getExhibitionById(id) {
    return allExhibitions.find(exhibition => exhibition.id === id);
}
