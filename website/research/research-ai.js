'use strict';

/* Shared Ask AI logic for all research pages.
 * Each page provides `window.buildPrompt()` which returns the prompt text.
 * Call `bindAskAi()` after page data is loaded.
 */

const RD_URL_INLINE_LIMIT = 7000; // above this, send a .md attachment instead of an inline prompt

function rdGoogleUrl(query) {
    return 'https://www.google.com/search?q=' + encodeURIComponent(query.trim()) + '&udm=50';
}

function rdIsFileMode(prompt) {
    return rdGoogleUrl(prompt).length > RD_URL_INLINE_LIMIT;
}

function rdMdFileName(count) {
    const d = new Date();
    const p = (n) => String(n).padStart(2, '0');
    return `research-${count}-items-${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}-${p(d.getHours())}${p(d.getMinutes())}.md`;
}

function rdDownloadMarkdown(filename, content) {
    const blob = new Blob([content], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 4000);
}

// In file mode the URL carries a short instruction; the data itself goes in the .md attachment.
function rdFileModeShortPrompt(prompt) {
    const firstLine = (prompt.split('\n')[0] || '').trim();
    return `${firstLine}\n\nI have attached a markdown file (.md) containing the full filtered list. Analyze the attached file.`;
}

function updateAiPreview() {
    const preview = document.getElementById('rd-ai-preview');
    const meter = document.getElementById('rd-ai-meter');
    const warning = document.getElementById('rd-ai-warning');
    if (!preview) return;
    const prompt = window.buildPrompt ? window.buildPrompt() : '';
    const fileMode = rdIsFileMode(prompt);
    preview.value = fileMode
        ? `${prompt}\n\n— too long for a URL (${prompt.length.toLocaleString()} chars). Opening will download a .md file with this list; attach it in AI Mode. —`
        : prompt;
    const chars = prompt.length;
    const urlLength = rdGoogleUrl(prompt).length;
    meter.textContent = fileMode
        ? `${chars.toLocaleString()} chars • sent as .md file`
        : `${chars.toLocaleString()} chars • URL ~${urlLength.toLocaleString()}`;
    warning.hidden = !fileMode;
    warning.textContent = fileMode ? 'Too long for Google AI Mode URL — clicking “Open” downloads a .md file; attach it in AI Mode.' : '';
    const goSpan = document.querySelector('#rd-ai-open span');
    if (goSpan) goSpan.textContent = fileMode ? 'Download .md & open AI Mode' : 'Open in Google AI Mode';
}

function bindAskAi() {
    const backdrop = document.getElementById('rd-ai-backdrop');
    const modal = document.getElementById('rd-ai-modal');
    const openBtn = document.getElementById('rd-ask-ai');
    const closeBtn = document.getElementById('rd-ai-close');
    const copyBtn = document.getElementById('rd-ai-copy');
    const goBtn = document.getElementById('rd-ai-open');
    const question = document.getElementById('rd-ai-question');
    const count = document.getElementById('rd-ai-count');
    const includeDesc = document.getElementById('rd-ai-include-desc');

    if (!openBtn) return;

    function openModal() {
        const ctx = document.getElementById('rd-ai-context');
        if (ctx && window.buildContextText) ctx.textContent = window.buildContextText();
        updateAiPreview();
        backdrop.hidden = false;
        modal.classList.add('open');
        modal.setAttribute('aria-hidden', 'false');
        document.body.classList.add('drawer-open');
        setTimeout(() => question.focus(), 100);
    }

    function closeModal() {
        backdrop.hidden = true;
        modal.classList.remove('open');
        modal.setAttribute('aria-hidden', 'true');
        document.body.classList.remove('drawer-open');
    }

    openBtn.addEventListener('click', openModal);
    if (closeBtn) closeBtn.addEventListener('click', closeModal);
    backdrop.addEventListener('click', closeModal);
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape') closeModal(); });
    question.addEventListener('input', updateAiPreview);
    if (count) count.addEventListener('change', updateAiPreview);
    if (includeDesc) includeDesc.addEventListener('change', updateAiPreview);

    copyBtn.addEventListener('click', async () => {
        const prompt = window.buildPrompt ? window.buildPrompt() : '';
        const text = rdIsFileMode(prompt) ? rdFileModeShortPrompt(prompt) : prompt;
        try { await navigator.clipboard.writeText(text); copyBtn.textContent = 'Copied ✓'; setTimeout(() => { copyBtn.textContent = 'Copy prompt'; }, 1400); }
        catch { copyBtn.textContent = 'Failed'; setTimeout(() => { copyBtn.textContent = 'Copy prompt'; }, 1400); }
    });
    goBtn.addEventListener('click', async () => {
        const prompt = window.buildPrompt ? window.buildPrompt() : '';

        // Too long for the URL: download a .md attachment and open AI Mode with a short prompt.
        if (rdIsFileMode(prompt)) {
            const count = (prompt.match(/^\d+\.\s/gm) || []).length;
            const filename = rdMdFileName(count);
            rdDownloadMarkdown(filename, `# Ask AI export\n\n${prompt}\n`);
            const shortPrompt = rdFileModeShortPrompt(prompt);
            try { await navigator.clipboard.writeText(shortPrompt); } catch {}
            window.open(rdGoogleUrl(shortPrompt), '_blank', 'noopener');
            return;
        }

        // Always copy first as backup (same pattern as app.js)
        try { await navigator.clipboard.writeText(prompt); } catch {}
        window.open(rdGoogleUrl(prompt), '_blank', 'noopener');
    });

    const promptsBtn = document.getElementById('rd-prompts-btn');
    const promptsMenu = document.getElementById('rd-prompts-menu');
    if (promptsBtn) {
        promptsBtn.addEventListener('click', (e) => { e.stopPropagation(); promptsMenu.hidden = !promptsMenu.hidden; });
        document.addEventListener('click', () => { promptsMenu.hidden = true; });
        promptsMenu.addEventListener('click', (e) => e.stopPropagation());
        promptsMenu.querySelectorAll('.prompts-item').forEach((item) => {
            item.addEventListener('click', () => {
                question.value = item.dataset.prompt;
                promptsMenu.hidden = true;
                updateAiPreview(pageTitle);
            });
        });
    }

    const addBtn = document.getElementById('rd-prompts-add');
    if (addBtn) {
        addBtn.addEventListener('click', () => {
            const custom = prompt('Enter your custom prompt:');
            if (custom && custom.trim()) {
                const list = document.getElementById('prompts-custom-list');
                const group = document.getElementById('prompts-custom-group');
                group.hidden = false;
                const btn = document.createElement('button');
                btn.className = 'prompts-item';
                btn.textContent = custom.trim().slice(0, 60) + (custom.trim().length > 60 ? '…' : '');
                btn.dataset.prompt = custom.trim();
                btn.addEventListener('click', () => { question.value = btn.dataset.prompt; promptsMenu.hidden = true; updateAiPreview(pageTitle); });
                list.appendChild(btn);
            }
        });
    }
}