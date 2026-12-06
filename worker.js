async function cumulative(env){
const c=JSON.parse(env.GA4_CREDENTIALS);
const enc=new TextEncoder();
const b64=b=>btoa(String.fromCharCode(...new Uint8Array(b))).replace(/=/g,"").replace(/\+/g,"-").replace(/\//g,"_");
const part=o=>b64(enc.encode(JSON.stringify(o)));
const now=Math.floor(Date.now()/1000);
const jwt=part({alg:"RS256",typ:"JWT"})+"."+part({iss:c.client_email,scope:"https://www.googleapis.com/auth/analytics.readonly",aud:"https://oauth2.googleapis.com/token",iat:now,exp:now+3600});
const pem=c.private_key.replace(/-----[^-]+-----/g,"").replace(/\s/g,"");
const key=await crypto.subtle.importKey("pkcs8",Uint8Array.from(atob(pem),x=>x.charCodeAt(0)),{name:"RSASSA-PKCS1-v1_5",hash:"SHA-256"},false,["sign"]);
const sig=await crypto.subtle.sign("RSASSA-PKCS1-v1_5",key,enc.encode(jwt));
const token=await fetch("https://oauth2.googleapis.com/token",{method:"POST",body:new URLSearchParams({grant_type:"urn:ietf:params:oauth:grant-type:jwt-bearer",assertion:jwt+"."+b64(sig)})});
if(!token.ok)return {error:"OAuth failed",status:token.status};
const t=await token.json();
const report=await fetch("https://analyticsdata.googleapis.com/v1beta/properties/"+encodeURIComponent(env.GA4_PROPERTY_ID || "567397577")+":runReport",{method:"POST",headers:{Authorization:"Bearer "+t.access_token,"Content-Type":"application/json"},body:JSON.stringify({dateRanges:[{startDate:"2026-12-01",endDate:"today"}],dimensions:[{name:"pagePath"}],metrics:[{name:"totalUsers"},{name:"screenPageViews"}],limit:"100000"})});
if(!report.ok)return {error:"Analytics API failed",status:report.status,details:(await report.text()).slice(0,1500)};
const d=await report.json();return {startDate:"2026-12-01",endDate:"today",rows:(d.rows||[]).map(x=>({path:x.dimensionValues[0].value,users:Number(x.metricValues[0].value),views:Number(x.metricValues[1].value)})),note:"Users per page are not additive",checkedAt:new Date().toISOString()};
}
async function realtimeBreakdown(env){
const c=JSON.parse(env.GA4_CREDENTIALS),enc=new TextEncoder();
const b64=b=>btoa(String.fromCharCode(...new Uint8Array(b))).replace(/=/g,"").replace(/\+/g,"-").replace(/\//g,"_");
const part=o=>b64(enc.encode(JSON.stringify(o))),now=Math.floor(Date.now()/1000);
const jwt=part({alg:"RS256",typ:"JWT"})+"."+part({iss:c.client_email,scope:"https://www.googleapis.com/auth/analytics.readonly",aud:"https://oauth2.googleapis.com/token",iat:now,exp:now+3600});
const pem=c.private_key.replace(/-----[^-]+-----/g,"").replace(/\s/g,"");
const key=await crypto.subtle.importKey("pkcs8",Uint8Array.from(atob(pem),x=>x.charCodeAt(0)),{name:"RSASSA-PKCS1-v1_5",hash:"SHA-256"},false,["sign"]);
const sig=await crypto.subtle.sign("RSASSA-PKCS1-v1_5",key,enc.encode(jwt));
const tr=await fetch("https://oauth2.googleapis.com/token",{method:"POST",body:new URLSearchParams({grant_type:"urn:ietf:params:oauth:grant-type:jwt-bearer",assertion:jwt+"."+b64(sig)})});
if(!tr.ok)return {error:"OAuth failed",status:tr.status};const tok=await tr.json();
const rr=await fetch("https://analyticsdata.googleapis.com/v1beta/properties/"+encodeURIComponent(env.GA4_PROPERTY_ID||"567397577")+":runRealtimeReport",{method:"POST",headers:{Authorization:"Bearer "+tok.access_token,"Content-Type":"application/json"},body:JSON.stringify({dimensions:[{name:"unifiedScreenName"}],metrics:[{name:"activeUsers"},{name:"screenPageViews"}],limit:"100"})});
if(!rr.ok)return {error:"Analytics API failed",status:rr.status,details:(await rr.text()).slice(0,1500)};
const d=await rr.json();return {windowMinutes:30,rows:(d.rows||[]).map(x=>({site:(x.dimensionValues[0].value||"").replace(/^SITE_/,""),activeUsers:Number(x.metricValues[0].value),views:Number(x.metricValues[1].value)})),note:"Grouped by ASCII page title labels; no custom dimension registration required.",checkedAt:new Date().toISOString()};
}
async function realtime(env){
const c=JSON.parse(env.GA4_CREDENTIALS);
const enc=new TextEncoder();
const b64=b=>btoa(String.fromCharCode(...new Uint8Array(b))).replace(/=/g,"").replace(/\+/g,"-").replace(/\//g,"_");
const part=o=>b64(enc.encode(JSON.stringify(o)));
const now=Math.floor(Date.now()/1000);
const jwt=part({alg:"RS256",typ:"JWT"})+"."+part({iss:c.client_email,scope:"https://www.googleapis.com/auth/analytics.readonly",aud:"https://oauth2.googleapis.com/token",iat:now,exp:now+3600});
const pem=c.private_key.replace(/-----[^-]+-----/g,"").replace(/\s/g,"");
const key=await crypto.subtle.importKey("pkcs8",Uint8Array.from(atob(pem),x=>x.charCodeAt(0)),{name:"RSASSA-PKCS1-v1_5",hash:"SHA-256"},false,["sign"]);
const sig=await crypto.subtle.sign("RSASSA-PKCS1-v1_5",key,enc.encode(jwt));
const token=await fetch("https://oauth2.googleapis.com/token",{method:"POST",body:new URLSearchParams({grant_type:"urn:ietf:params:oauth:grant-type:jwt-bearer",assertion:jwt+"."+b64(sig)})});
if(!token.ok)return {error:"OAuth failed",status:token.status};
const t=await token.json();
const report=await fetch("https://analyticsdata.googleapis.com/v1beta/properties/"+encodeURIComponent(env.GA4_PROPERTY_ID || "567397577")+":runRealtimeReport",{method:"POST",headers:{Authorization:"Bearer "+t.access_token,"Content-Type":"application/json"},body:JSON.stringify({metrics:[{name:"activeUsers"},{name:"screenPageViews"}]})});
if(!report.ok)return {error:"Analytics API failed",status:report.status,details:(await report.text()).slice(0,1500)};
const d=await report.json();return {activeUsers:Number(d.rows?.[0]?.metricValues?.[0]?.value||0),views:Number(d.rows?.[0]?.metricValues?.[1]?.value||0),windowMinutes:30,checkedAt:new Date().toISOString()};
}
export default {async fetch(req,env){const u=new URL(req.url), origin="https://history-in-the-making.github.io";const h={"Access-Control-Allow-Origin":origin,"Access-Control-Allow-Methods":"GET, POST, OPTIONS","Access-Control-Allow-Headers":"Content-Type","Content-Type":"application/json","Cache-Control":"no-store"};const out=(v,s=200)=>new Response(JSON.stringify(v),{status:s,headers:h});if(req.method==="OPTIONS")return new Response(null,{status:204,headers:h});try{if(req.method==="GET"&&u.pathname==="/analytics/cumulative"){const d=await cumulative(env);return out(d,d.error?502:200);}if(req.method==="GET"&&u.pathname==="/analytics/realtime"){const d=await realtime(env);return out(d,d.error?502:200);}if(req.method==="GET"&&u.pathname==="/analytics/realtime/pages"){const d=await realtimeBreakdown(env);return out(d,d.error?502:200);}if(req.method==="GET"){const page=u.searchParams.get("page");if(!page)return out({status:"ok"});if(page.length>500)return out({error:"Invalid page"},400);const {results}=await env.DB.prepare("SELECT id,name,body,created_at FROM comments WHERE page=? ORDER BY id DESC LIMIT 100").bind(page).all();return out(results);}if(req.method==="POST"){if(req.headers.get("Origin")!==origin)return out({error:"Forbidden"},403);const raw=await req.text();if(raw.length>12000)return out({error:"Too large"},413);const d=JSON.parse(raw);const page=String(d.page||""),name=String(d.name||"匿名").trim().slice(0,80)||"匿名",body=String(d.body||"").trim();if(!page.startsWith("/blog-test-01/")||page.length>500||!body||body.length>2000)return out({error:"Invalid input"},400);await env.DB.prepare("INSERT INTO comments(page,name,body) VALUES(?,?,?)").bind(page,name,body).run();return out({ok:true},201);}return out({error:"Method not allowed"},405);}catch(e){return out({error:"Request failed"},500);}}};