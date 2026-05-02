document.addEventListener('DOMContentLoaded', () => {
    const startBtn = document.getElementById('start-btn');
    const stopBtn = document.getElementById('stop-btn');
    const statusDot = document.getElementById('status-dot');
    const statusText = document.getElementById('status-text');
    const resultsContainer = document.getElementById('results-container');
    const lastScanTime = document.getElementById('last-scan-time');

    let pollInterval = null;

    // Fetch initial status
    fetchStatus();

    startBtn.addEventListener('click', async () => {
        const settings = {
            market: document.getElementById('market-select').value,
            target_rsi: parseFloat(document.getElementById('target_rsi').value),
            sma_short: parseInt(document.getElementById('sma_short').value),
            sma_long: parseInt(document.getElementById('sma_long').value),
            rsi_len: parseInt(document.getElementById('rsi_len').value)
        };

        await fetch('/api/settings', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(settings)
        });

        await fetch('/api/start', { method: 'POST' });
        fetchStatus();
    });

    stopBtn.addEventListener('click', async () => {
        await fetch('/api/stop', { method: 'POST' });
        fetchStatus();
    });

    async function fetchStatus() {
        try {
            const res = await fetch('/api/status');
            const data = await res.json();
            
            updateUI(data);

            if (data.settings.is_running && !pollInterval) {
                pollInterval = setInterval(fetchStatus, 5000); // Poll every 5s
            } else if (!data.settings.is_running && pollInterval) {
                clearInterval(pollInterval);
                pollInterval = null;
            }
        } catch (e) {
            console.error("Failed to fetch status", e);
        }
    }

    function updateUI(data) {
        // Update controls
        if (data.settings.is_running) {
            startBtn.classList.add('hidden');
            stopBtn.classList.remove('hidden');
            statusDot.style.background = '#10b981';
            statusDot.style.boxShadow = '0 0 10px #10b981';
            statusText.textContent = 'Scanner Running (30m Interval)';
        } else {
            stopBtn.classList.add('hidden');
            startBtn.classList.remove('hidden');
            statusDot.style.background = '#ef4444';
            statusDot.style.boxShadow = 'none';
            statusText.textContent = 'Scanner Stopped';
        }

        if (data.last_scan_time) {
            lastScanTime.textContent = `Last Scan: ${data.last_scan_time}`;
        }

        renderResults(data.results);
    }

    function renderResults(data) {
        if (!data || data.length === 0) {
            resultsContainer.innerHTML = `
                <div class="empty-state glass-panel">
                    <p>Waiting for scan results...</p>
                </div>
            `;
            return;
        }

        resultsContainer.innerHTML = '';

        data.forEach((item, index) => {
            const card = document.createElement('div');
            card.className = 'result-card glass-panel';
            
            const getBadgeClass = (val) => {
                if (typeof val !== 'string') return 'neutral';
                const lower = val.toLowerCase();
                if (lower.includes('buy') || lower.includes('bullish')) return 'bullish';
                if (lower.includes('sell') || lower.includes('bearish')) return 'bearish';
                return 'neutral';
            };

            card.innerHTML = `
                <div class="card-header">
                    <h3>#${index + 1} ${item.Ticker}</h3>
                    <span class="price">Score: ${item.Score}</span>
                </div>
                <div class="card-body">
                    <div class="indicator-row">
                        <span class="indicator-label">30m RSI</span>
                        <span class="badge ${item['30m_RSI'] <= 30 ? 'bullish' : 'neutral'}">${item['30m_RSI']}</span>
                    </div>
                    <div class="indicator-row">
                        <span class="indicator-label">Daily MA Cross</span>
                        <span class="badge ${getBadgeClass(item.MA_Cross)}">${item.MA_Cross}</span>
                    </div>
                    <div class="indicator-row">
                        <span class="indicator-label">Daily MACD</span>
                        <span class="badge ${getBadgeClass(item.MACD)}">${item.MACD}</span>
                    </div>
                </div>
                <div class="card-footer">
                    <div class="overall ${getBadgeClass(item.Overall)}">${item.Overall}</div>
                </div>
            `;
            
            resultsContainer.appendChild(card);
        });
    }
});
