export default {async fetch(req,env){
const origin="https://history-in-the-making.github.io";
const headers={"Access-Control-Allow-Origin":origin,"Access-Control-Allow-Methods":"GET, POST, OPTIONS","Access-Control-Allow-Headers":"Content-Type","Content-Type":"application/json","Cache-Control":"no-store"};
const reply=(v,status=200)=>new Response(JSON.stringify(v),{status,headers});
if(req.method==="OPTIONS")return new Response(null,{status:204,headers});
try{
const page=new URL(req.url).searchParams.get("page")||"";
if(!/^\/blog-test-01\/(?:[\w-]+\/)?posts\/[\w.-]+\.html$/.test(page))return reply({error:"Invalid page"},400);
if(req.method==="GET"){const {results}=await env.DB.prepare("SELECT id,name,body,created_at FROM comments WHERE page=? ORDER BY id DESC LIMIT 100").bind(page).all();return reply(results);}
if(req.method==="POST"){
if(req.headers.get("Origin")!==origin)return reply({error:"Forbidden"},403);
const raw=await req.text();if(raw.length>10000)return reply({error:"Too large"},413);
const d=JSON.parse(raw),name=String(d.name||"匿名").trim().slice(0,40)||"匿名",body=String(d.body||"").trim();
if(!body||body.length>2000)return reply({error:"Invalid comment"},400);
const r=await env.DB.prepare("INSERT INTO comments(page,name,body) SELECT ?,?,? WHERE NOT EXISTS (SELECT 1 FROM comments WHERE page=? AND created_at>datetime('now','-10 seconds'))").bind(page,name,body,page).run();
return r.meta.changes?reply({success:true},201):reply({error:"Try again shortly"},429);
}return reply({error:"Method not allowed"},405);
}catch{return reply({error:"Server error"},500);}
}};