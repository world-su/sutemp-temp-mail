/* SuTemp shared: theme (single bind), reveal. */
(function(){
"use strict";
var root=document.documentElement;
/* theme: pre-paint snippet in <head> set .dark; here only bind + label */
function label(){
  var b=document.getElementById("themeBtn");
  if(b)b.textContent=root.classList.contains("dark")?"浅色":"深色";
}
window.toggleDark=function(){
  var d=root.classList.toggle("dark");
  try{localStorage.sutempDark=d?"1":"0"}catch(e){}
  label();
};
label();
/* card reveal (transform/opacity only, failsafe visible) */
if(!matchMedia("(prefers-reduced-motion: reduce)").matches){
  root.classList.add("anim");
  var cards=document.querySelectorAll(".card");
  if("IntersectionObserver" in window){
    var io=new IntersectionObserver(function(es){
      es.forEach(function(e){if(e.isIntersecting){e.target.classList.add("in");io.unobserve(e.target)}});
    },{threshold:.04});
    cards.forEach(function(c){io.observe(c)});
  }else cards.forEach(function(c){c.classList.add("in")});
  setTimeout(function(){cards.forEach(function(c){c.classList.add("in")})},900);
}
})();

/* experience pack: skeleton, number roll, addr pop, new-mail highlight */
(function(){
"use strict";
var addr=document.getElementById("addr");
if(addr){
  var last=addr.textContent;
  if(last.indexOf("生成中")>-1)addr.classList.add("skel");
  new MutationObserver(function(){
    var t=addr.textContent;
    if(t!==last){last=t;addr.classList.remove("skel");addr.classList.remove("pop");void addr.offsetWidth;addr.classList.add("pop")}
  }).observe(addr,{childList:true,characterData:true,subtree:true});
}
var tiles=document.getElementById("tiles");
if(tiles){
  var busy=false;
  new MutationObserver(function(){
    if(busy)return;busy=true;
    tiles.querySelectorAll(".tile b").forEach(function(b){
      var target=parseInt(b.textContent,10);if(isNaN(target))return;
      var start=performance.now(),dur=600;
      (function step(now){var k=Math.min(1,(now-start)/dur);b.textContent=Math.round(target*(1-Math.pow(1-k,3)));if(k<1)requestAnimationFrame(step)})(start);
    });
    setTimeout(function(){busy=false},650);
  }).observe(tiles,{childList:true});
}
var list=document.getElementById("list"),seen={};
if(list){
  new MutationObserver(function(){
    list.querySelectorAll(".mail").forEach(function(m,i){
      var key=m.textContent.slice(0,60);
      if(i===0&&Object.keys(seen).length&&!seen[key])m.classList.add("newmail");
      seen[key]=1;
    });
  }).observe(list,{childList:true});
}
})();

/* PWA: register service worker (shell-only cache), auto-update, install entry.
   No popup: the footer <details> is the only entry; the install button inside
   it appears only when the browser offers beforeinstallprompt. */
(function(){
"use strict";
var standalone = (window.matchMedia && matchMedia("(display-mode: standalone)").matches) || navigator.standalone === true;
var box = document.querySelector(".pwa-install");
if (standalone && box) box.style.display = "none";  // already installed
var deferred = null;
var btn = document.querySelector(".pwa-btn");
window.addEventListener("beforeinstallprompt", function(e){
  e.preventDefault(); deferred = e;
  if (btn && !standalone) btn.hidden = false;
});
if (btn) btn.addEventListener("click", function(){
  if (!deferred) return;
  deferred.prompt();
  deferred.userChoice.then(function(){ deferred = null; btn.hidden = true; });
});
window.addEventListener("appinstalled", function(){ if (box) box.style.display = "none"; });
if ("serviceWorker" in navigator && location.protocol === "https:") {
  var hadController = !!navigator.serviceWorker.controller, reloaded = false;
  navigator.serviceWorker.addEventListener("controllerchange", function(){
    if (hadController && !reloaded) { reloaded = true; location.reload(); }  // new shell took over
  });
  window.addEventListener("load", function(){
    navigator.serviceWorker.register("/sw.js", {updateViaCache: "none"}).then(function(reg){
      reg.update().catch(function(){});
      setInterval(function(){ reg.update().catch(function(){}); }, 60 * 60 * 1000);
    }).catch(function(){});
  });
}
})();
