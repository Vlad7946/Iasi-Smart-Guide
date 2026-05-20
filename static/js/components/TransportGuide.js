import {MessageFactory} from './chatarea/MessageFactory.js'

function escapeHtml(text) {
    const el = document.createElement('div')
    el.textContent = text ?? ''
    return el.innerHTML
}

function buildOsmEmbedUrl(detail) {
    const points = []
    for (const dir of detail.directions || []) {
        for (const p of dir.shape || []) {
            if (p?.[0] != null && p?.[1] != null) points.push([p[0], p[1]])
        }
        for (const s of dir.stops || []) {
            if (s.lat != null && s.lon != null) points.push([s.lat, s.lon])
        }
    }
    for (const v of (detail.live?.vehicles) || []) {
        if (v.lat != null && v.lng != null) points.push([v.lat, v.lng])
    }
    if (!points.length) {
        return 'https://www.openstreetmap.org/export/embed.html?bbox=27.54%2C47.14%2C27.62%2C47.20&layer=mapnik'
    }
    const lats = points.map((p) => p[0])
    const lons = points.map((p) => p[1])
    const pad = 0.008
    const minLon = Math.min(...lons) - pad
    const minLat = Math.min(...lats) - pad
    const maxLon = Math.max(...lons) + pad
    const maxLat = Math.max(...lats) + pad
    return `https://www.openstreetmap.org/export/embed.html?bbox=${minLon}%2C${minLat}%2C${maxLon}%2C${maxLat}&layer=mapnik`
}

function frequencyLine(detail, staticInfo) {
    const freq = detail?.frequency || {}
    const text = freq.display || staticInfo?.frequency
    if (!text) return ''
    const label = freq.is_live ? 'Frequency (live estimate)' : 'Frequency'
    return `<p><strong>${label}:</strong> ${escapeHtml(text)}</p>`
}

function buildStopsHtml(direction) {
    const stops = direction.stops || []
    if (!stops.length) return '<p class="transport-card-muted">No stops in feed.</p>'
    const items = stops
        .map((s, i) => `<li><span class="stop-seq">${i + 1}</span> ${escapeHtml(s.name)}</li>`)
        .join('')
    const more =
        direction.stop_count > stops.length
            ? `<p class="transport-card-muted">+ ${direction.stop_count - stops.length} more stops</p>`
            : ''
    return `<ol class="transport-stop-list">${items}</ol>${more}`
}

function renderLiveRouteCard(detail) {
    const live = detail.live || {}
    const staticInfo = detail.static_info || {}
    const sources = detail.data_sources || {}
    const liveClass = live.is_active ? 'is-active' : 'is-idle'
    const vehicleLabel =
        live.vehicle_count === 1
            ? '1 vehicle on live GPS now'
            : `${live.vehicle_count || 0} vehicles on live GPS now`

    const directionsHtml = (detail.directions || [])
        .map((dir) => {
            const head = escapeHtml(dir.headsign || 'Direction')
            return `<div class="transport-direction"><h5 class="transport-direction-title">Towards ${head}</h5>${buildStopsHtml(dir)}</div>`
        })
        .join('')

    const vehicleList = (live.vehicles || [])
        .filter((v) => v.lat != null && v.lng != null)
        .slice(0, 6)
        .map(
            (v) =>
                `<li>GPS: ${Number(v.lat).toFixed(5)}, ${Number(v.lng).toFixed(5)}` +
                `${v.fleet_id ? ` · fleet ${escapeHtml(String(v.fleet_id))}` : ''}</li>`
        )
        .join('')

    const wrap = document.createElement('div')
    wrap.className = 'message assistant-message transport-route-message'
    wrap.innerHTML = `
        <div class="message-content transport-route-card">
            <div class="transport-live-badge ${liveClass}">
                <i class="fas fa-satellite-dish"></i> LIVE · Tranzy Open Data · ${escapeHtml(detail.updated_at_display || '')}
            </div>
            <h4 class="transport-card-title">${escapeHtml(detail.label || 'Route')}</h4>
            <p class="transport-card-route">${escapeHtml(detail.route_long_name || '')}</p>
            <p class="transport-card-live-count ${liveClass}"><i class="fas fa-location-dot"></i> ${escapeHtml(vehicleLabel)}</p>
            <iframe class="transport-route-map" title="Map" loading="lazy" src="${buildOsmEmbedUrl(detail)}"></iframe>
            ${vehicleList ? `<ul class="transport-gps-list">${vehicleList}</ul>` : ''}
            <div class="transport-card-meta">
                ${staticInfo.operating_hours ? `<p><strong>Hours:</strong> ${escapeHtml(staticInfo.operating_hours)}</p>` : ''}
                ${frequencyLine(detail, staticInfo)}
                ${sources.schedule_url ? `<p><a class="transport-schedule-link" href="${escapeHtml(sources.schedule_url)}" target="_blank" rel="noopener">Official timetable</a></p>` : ''}
            </div>
            <div class="transport-stops-panel"><h5 class="transport-stops-heading">Stops (GTFS live)</h5>${directionsHtml}</div>
            <p class="transport-card-source">CTP Iași Open Data · tranzy.ai · OpenStreetMap</p>
        </div>
    `
    return wrap
}

export class TransportGuide extends HTMLElement {
    connectedCallback() {
        if (this.dataset.built === '1') return

        const hasChat = this.querySelector('.chat-messages')
        if (!hasChat) {
            const template = document.getElementById('transport-chat-template')
            if (!template) {
                console.error('Transport chat template missing')
                return
            }
            const clone = template.content.cloneNode(true)
            const originalChildren = Array.from(this.children)
            this.innerHTML = ''
            this.appendChild(clone)
            originalChildren.forEach((child) => {
                if (child.tagName === 'CHAT-INPUT') this.appendChild(child)
            })
            const defaultMsgTemplate = document.getElementById('transport-default-message-template')
            if (defaultMsgTemplate && this.querySelector('.messages-slot')) {
                this.querySelector('.messages-slot').appendChild(defaultMsgTemplate.content.cloneNode(true))
            }
        }

        this.dataset.built = '1'
        this.messagesSlot = this.querySelector('.messages-slot')
        if (!this.querySelector('.welcome-banner')) {
            const defaultMsgTemplate = document.getElementById('transport-default-message-template')
            if (defaultMsgTemplate && this.messagesSlot) {
                this.messagesSlot.prepend(defaultMsgTemplate.content.cloneNode(true))
            }
        }
        this.refreshLiveStatus()
        this._liveStatusTimer = setInterval(() => this.refreshLiveStatus(), 30000)
        if (window.hideTranzyLive) window.hideTranzyLive()
    }

    refreshLiveStatus() {
        const el = this.querySelector('#transportLiveStatus')
        if (!el) return
        fetch(`/api/transport-realtime?t=${Date.now()}`)
            .then((res) => res.json())
            .then((data) => {
                if (!data.configured) {
                    el.textContent = 'Live GPS: add TRANZY_API_KEY in .env'
                    return
                }
                if (data.error) {
                    el.textContent = `Live GPS error: ${data.error}`
                    return
                }
                el.textContent = `Live GPS: ${data.total_vehicles || 0} vehicles tracked.`
                el.classList.add('is-live')
            })
            .catch(() => {
                el.textContent = 'Could not load live status.'
            })
    }

    disconnectedCallback() {}

    async refreshTranzyPanel() {
        const body = this.tranzyPanelBody || this.querySelector('#tranzyLivePanelBody')
        const status = this.querySelector('#transportLiveStatus')
        try {
            const res = await fetch(`/api/transport-realtime?t=${Date.now()}`)
            const data = await res.json()
            if (!data.configured) {
                const msg = 'Tranzy: add TRANZY_API_KEY in .env and restart server.'
                if (body) body.innerHTML = `<p class="tranzy-panel-error">${msg}</p>`
                if (status) status.textContent = msg
                return
            }
            if (data.error) {
                if (body) body.innerHTML = `<p class="tranzy-panel-error">${escapeHtml(data.error)}</p>`
                if (status) status.textContent = data.error
                return
            }
            const trams = (data.tram_routes_active || []).slice(0, 5).join(', ') || '—'
            const buses = (data.bus_routes_active || []).slice(0, 5).join(', ') || '—'
            const t = data.updated_at ? new Date(data.updated_at).toLocaleTimeString('ro-RO') : ''
            const line =
                `${data.total_vehicles || 0} vehicule GPS · ${data.routes_in_service || 0} linii · ${t}`
            if (body.tagName === 'SPAN') body.textContent = line
            else if (body) body.textContent = line
            if (status) {
                status.textContent = `Live GPS: ${data.total_vehicles || 0} vehicles tracked.`
                status.classList.add('is-live')
            }
        } catch {
            const err = 'Could not reach Tranzy API. Is the server running on port 5001?'
            if (body) body.innerHTML = `<p class="tranzy-panel-error">${err}</p>`
            if (status) status.textContent = err
        }
    }

    async loadLiveLine(message, alsoInChat = false) {
        const preview = this.livePreview || this.querySelector('#transportLivePreview')
        if (preview) preview.innerHTML = '<p class="transport-preview-loading">Loading live route from Tranzy…</p>'

        try {
            const res = await fetch(
                `/api/transport-live-cards?message=${encodeURIComponent(message)}&t=${Date.now()}`
            )
            const data = await res.json()
            if (data.error) {
                if (preview) preview.innerHTML = `<p class="tranzy-panel-error">${escapeHtml(data.error)}</p>`
                return
            }
            if (data.html && preview) {
                preview.innerHTML = data.html
            } else if (data.route_details?.length) {
                preview.innerHTML = ''
                for (const detail of data.route_details) {
                    if (!detail?.error) preview.appendChild(renderLiveRouteCard(detail))
                }
            } else if (preview) {
                preview.innerHTML = '<p class="tranzy-panel-error">Line not found in GTFS.</p>'
            }

            if (alsoInChat && data.route_details?.length) {
                this.addRouteCards(data.route_details)
            } else if (alsoInChat && data.html && this.messagesSlot) {
                this.messagesSlot.querySelectorAll('.transport-route-message').forEach((el) => el.remove())
                const wrap = document.createElement('div')
                wrap.innerHTML = data.html
                while (wrap.firstChild) this.messagesSlot.appendChild(wrap.firstChild)
                this.scrollToBottom()
            }
        } catch (e) {
            console.error('loadLiveLine', e)
            if (preview) preview.innerHTML = '<p class="tranzy-panel-error">Failed to load live data.</p>'
        }
    }

    scrollToBottom() {
        const container = this.querySelector('.chat-messages')
        if (!container) return
        container.scrollTop = container.scrollHeight
    }

    addMessage(type, content, isHtml = false, options = {}) {
        const msg = MessageFactory.createMessage(type, content, isHtml)
        if (!msg) return null
        if (!this.messagesSlot) this.messagesSlot = this.querySelector('.messages-slot')
        if (!this.messagesSlot) return null

        if (options.replaceSelection) {
            this.messagesSlot.querySelectorAll('.message.selection-detail').forEach((el) => el.remove())
            msg.classList.add('selection-detail')
        }

        this.messagesSlot.appendChild(msg)
        this.scrollToBottom()
        return msg
    }

    addRouteCards(details) {
        if (!this.messagesSlot) this.messagesSlot = this.querySelector('.messages-slot')
        if (!this.messagesSlot || !details?.length) return

        this.messagesSlot.querySelectorAll('.transport-route-message').forEach((el) => el.remove())

        for (const detail of details) {
            if (!detail || detail.error) continue
            this.messagesSlot.appendChild(renderLiveRouteCard(detail))
        }

        if (this.livePreview) {
            this.livePreview.innerHTML = ''
            this.messagesSlot.querySelectorAll('.transport-route-message').forEach((card) => {
                this.livePreview.appendChild(card.cloneNode(true))
            })
        }

        this.scrollToBottom()
    }

    reset() {
        if (!this.messagesSlot) this.messagesSlot = this.querySelector('.messages-slot')
        if (!this.messagesSlot) return
        this.messagesSlot.innerHTML = ''
        const template = document.getElementById('transport-default-message-template')
        if (template) {
            this.messagesSlot.appendChild(template.content.cloneNode(true))
        } else {
            const welcome = document.createElement('div')
            welcome.className = 'message assistant-message welcome-banner'
            welcome.innerHTML =
                '<div class="message-content">' +
                '<p>Întreabă despre o linie, de ex. <strong>tell me about tram 3</strong>.</p></div>'
            this.messagesSlot.appendChild(welcome)
        }
        if (window.hideTranzyLive) window.hideTranzyLive()
        this.refreshLiveStatus()
        this.scrollToBottom()
    }
}

customElements.define('transport-guide', TransportGuide)
