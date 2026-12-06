const adsSelectors = ADS_CFG.ad_selectors.join(",");
const closeSelectors = ADS_CFG.close_selectors.join(",");

const adsSweep = ()=>{
    document.querySelectorAll(adsSelectors).forEach( ad =>{
        const closeBtn = ad.querySelector(closeSelectors);
        if (closeBtn){closeBtn.click();}
        ad.remove();
    });
};
let queued = false;
const schedule = ()=>{
    if (queued) return;
    queued = true;
    requestAnimationFrame(()=>{ queued = false; adsSweep();});
};
const start =()=>{
    adsSweep();
    new MutationObserver(schedule).observe(document.documentElement, {
        childList: true,
        subtree: true,
    });
};
if (document.readyState === "loading"){
    document.addEventListener("DOMContentLoaded", start);
} else{
    start();
}