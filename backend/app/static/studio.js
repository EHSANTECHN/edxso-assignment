"use strict";
(() => {
  const $ = id => document.getElementById(id);
  const base = window.DEMO_API_BASE || "";
  let token = null, timer = null, lastRequest = null, busy = false;
  const dashboard = new URL(location.href);
  if (dashboard.hostname.endsWith(".app.github.dev")) {
    dashboard.hostname = dashboard.hostname.replace(/-\d+\.app\.github\.dev$/, "-3000.app.github.dev");
    dashboard.port = "";
  } else {
    dashboard.port = "3000";
  }
  dashboard.pathname = "/d/edxso-overview";
  dashboard.search = "";
  dashboard.hash = "";
  $("dashboard-link").href = dashboard.href;
  function message(text, error=false) { $("message").textContent=text; $("message").className=error?"error":""; }
  async function api(path, method="GET", body=null, key=null) {
    const requestToken=token;
    const headers={"Content-Type":"application/json"};
    if(token) headers.Authorization="Bearer "+token;
    if(key) headers["Idempotency-Key"]=key;
    const response=await fetch(base+path,{method,headers,body:body===null?null:JSON.stringify(body)});
    const data=response.status===204?null:await response.json().catch(()=>({detail:"Request rejected with HTTP "+response.status+"."}));
    if(requestToken!==token && requestToken!==null) throw new Error("The session changed. Please try again.");
    if(!response.ok) throw new Error(typeof data.detail==="string"?data.detail:"Request rejected. Check the form values.");
    return data;
  }
  async function wallet() {
    const user=await api("/api/auth/me");
    $("account-name").textContent=user.username;
    $("balance").textContent=user.balance;
    $("reserved").textContent=user.reserved_credits;
    $("available").textContent=user.available_credits;
    return user;
  }
  async function poll(id) {
    try {
      const job=await api("/api/jobs/"+encodeURIComponent(id));
      $("job-id").textContent=job.job_id;
      $("job-status").textContent=job.status[0].toUpperCase()+job.status.slice(1);
      $("job-badge").textContent="Attempt "+job.attempts;
      $("job-result").textContent=job.result?JSON.stringify(job.result,null,2):(job.error_code||"Background processing in progress.");
      await wallet();
      if(["finished","failed"].includes(job.status)) {
        clearInterval(timer);timer=null;
        message(job.status==="finished"?"Generation finished. One credit was charged.":"Generation failed. Its reserved credit was released.");
      }
    } catch(error) {message(error.message,true);}
  }
  function requestKey() {
    if (typeof crypto.randomUUID === "function") return crypto.randomUUID();
    const bytes = new Uint8Array(16);
    crypto.getRandomValues(bytes);
    bytes[6] = (bytes[6] & 15) | 64;
    bytes[8] = (bytes[8] & 63) | 128;
    const hex = Array.from(bytes, value => value.toString(16).padStart(2, "0")).join("");
    return hex.slice(0,8)+"-"+hex.slice(8,12)+"-"+hex.slice(12,16)+"-"+hex.slice(16,20)+"-"+hex.slice(20);
  }
  async function submit(repeat) {
    if(busy)return;
    busy=true;$("generate").disabled=true;$("retry").disabled=true;
    try {
      if(!repeat)lastRequest={key:requestKey(),body:{simulate_failure:$("simulate-failure").checked}};
      if(!lastRequest)throw new Error("Submit a job first.");
      const job=await api("/api/generate","POST",lastRequest.body,lastRequest.key);
      message(job.replayed?"Original job returned. No additional reservation was created.":"Job accepted. One credit reserved while generation runs.");
      if(timer)clearInterval(timer);
      await poll(job.job_id);
      if(!["finished","failed"].includes(job.status))timer=setInterval(()=>poll(job.job_id),2500);
    } catch(error) {message(error.message,true);}
    finally {busy=false;$("generate").disabled=false;$("retry").disabled=!lastRequest;}
  }
  $("auth-form").addEventListener("submit",async event=>{
    event.preventDefault();
    if(busy)return;busy=true;
    const buttons=event.currentTarget.querySelectorAll("button");buttons.forEach(b=>b.disabled=true);
    try {
      const body={username:$("username").value,password:$("password").value};
      if(event.submitter?.value==="register")await api("/api/auth/register","POST",body);
      const session=await api("/api/auth/login","POST",body);
      token=session.access_token;$("password").value="";
      await wallet();$("auth-panel").hidden=true;$("workspace").hidden=false;message("Signed in. Tokens stay in memory and are never displayed.");
    }catch(error){message(error.message,true);}
    finally{busy=false;buttons.forEach(b=>b.disabled=false);}
  });
  $("generate").addEventListener("click",()=>submit(false));
  $("retry").addEventListener("click",()=>submit(true));
  $("logout").addEventListener("click",async()=>{
    try{await api("/api/auth/logout","POST");}catch{}
    token=null;lastRequest=null;clearInterval(timer);timer=null;
    $("workspace").hidden=true;$("auth-panel").hidden=false;$("job-result").textContent="Submit a generation to follow its progress.";$("job-id").textContent="";message("Signed out.");
  });
  api("/health/ready").then(()=>$("health").textContent="Services ready").catch(()=>$("health").textContent="Service check failed");
})();
