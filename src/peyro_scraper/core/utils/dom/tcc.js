const consentBox = "[id*='cookie' i], [class*='cookie' i], [id*='consent' i], [class*='consent' i], [id*='gdpr' i], [class*='gdpr' i]";
let tccQueued = false;
const tccSweep = ()=>{
    for(const b of document.querySelectorAll("button, [role='button']")){
        const t = (b.innerText || "").trim().toLowerCase();
        if (TCC_WORDS.includes(t) && b.closest(consentBox)){b.click(); return;}
    }
};
const tccSchedule = ()=>{
    if (tccQueued) return;
    tccQueued = true;
    requestAnimationFrame(()=>{ tccQueued = false; tccSweep(); });
};
const tccStart = ()=>{
    tccSweep();
    new MutationObserver(tccSchedule).observe(document.documentElement, {childList: true, subtree: true});
};
if (document.readyState === "loading"){
    document.addEventListener("DOMContentLoaded", tccStart);
} else {
    tccStart();
}