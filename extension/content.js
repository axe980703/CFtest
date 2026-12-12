const api = typeof browser !== "undefined" ? browser : chrome;
const RETRY_MS = 200;


function grabCodeforces() {
    return {
        inp: Array.from(document.querySelectorAll('div.input pre')).map(x => x.innerText.trim()),
        out: Array.from(document.querySelectorAll('div.output pre')).map(x => x.innerText.trim())
    };
}


function grabAtcoder() {
    const root = document.querySelector('#task-statement .lang-en')
              || document.querySelector('#task-statement .lang-ja')
              || document.querySelector('#task-statement');
    const inp = [], out = [];
    if (!root) return {inp, out};
    
    root.querySelectorAll('h3').forEach(h => {
        const pre = h.parentElement.querySelector('pre');
        if (!pre) return;
        const title = h.textContent.trim();
        if (/^(Sample Input|入力例)/.test(title)) {
            inp.push(pre.textContent.trim());
        } else if (/^(Sample Output|出力例)/.test(title)) {
            out.push(pre.textContent.trim());
        }
    });
    return {inp, out};
}


const payload = (location.hostname === "atcoder.jp" ? grabAtcoder() : grabCodeforces());

let delivered = false;
let running = false;

async function isEnabled() {
    const { enabled } = await api.storage.local.get("enabled");
    return enabled ?? true;
}

async function send() {
    try {
        const reply = await api.runtime.sendMessage({ type: "CFTEST_GRAB", payload });
        return reply?.ok === true;
    } catch (e) {
        return false;
    }
}

async function attempt() {
    if (delivered || running) return;
    running = true;
    while (!delivered && await isEnabled()) {
        delivered = await send();
        if (!delivered) await new Promise(r => setTimeout(r, RETRY_MS));
    }
    running = false;
}

api.storage.onChanged.addListener((changes) => {
    if (changes.enabled?.newValue === true) attempt();
});

document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible" && payload.inp.length > 0) {
        delivered = false;
        attempt();
    }
});


if (payload.inp.length > 0) attempt();
