// Build supplies the exported Django workspace and the shared reference assets.
const esc = value => String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const json = (value,status=200) => Response.json(value,{status,headers:{"cache-control":"no-store"}});
const html = value => new Response(value,{headers:{"content-type":"text/html; charset=utf-8","cache-control":"no-store","x-content-type-options":"nosniff","content-security-policy":"default-src 'self'; img-src 'self' blob:; object-src 'none'; base-uri 'none'; form-action 'self'" }});
const uuid = id => /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(id||"");
const state = job => Date.now()-job.created < 2000 ? "queued" : Date.now()-job.created < 8000 ? "processing" : "completed";
const details = j => esc(j.duration)+" sec · "+esc(j.resolution)+" · "+(j.ratio==="portrait"?"9:16":"16:9");
function binary(key,request,filename) {
  const encoded = assets[key];
  if (!encoded) return new Response("Missing asset",{status:404});
  const bytes = Uint8Array.from(atob(encoded),c=>c.charCodeAt(0));
  const type = {js:"text/javascript",css:"text/css",svg:"image/svg+xml",webp:"image/webp",woff2:"font/woff2",mp4:"video/mp4"};
  const headers = {"content-type":type[key.split(".").pop()]||"application/octet-stream","accept-ranges":"bytes","x-content-type-options":"nosniff","cache-control":key.startsWith("/static/")?"private, max-age=3600":"private, no-store"};
  if(filename) headers["content-disposition"]='attachment; filename="'+filename+'"';
  const range = /^bytes=(\d+)-(\d*)$/.exec(request.headers.get("range")||"");
  if(range) {
    const start=Number(range[1]),end=Math.min(bytes.length-1,range[2]?Number(range[2]):bytes.length-1);
    if(start>end) return new Response(null,{status:416,headers:{"content-range":"bytes */"+bytes.length}});
    return new Response(bytes.slice(start,end+1),{status:206,headers:{...headers,"content-range":"bytes "+start+"-"+end+"/"+bytes.length}});
  }
  return new Response(bytes,{headers});
}
function jobActions(j) {
  return '<div class="actions"><a class="ghost" href="/?view='+j.id+'">Preview</a><a class="ghost" href="/?reuse='+j.id+'">Reuse settings</a>'+
    (state(j)==="completed"?'<a class="ghost" href="/media/'+j.id+'/download/">Download MP4</a>':'')+
    '<form method="post" data-confirm="Delete this generation?" action="/history/'+j.id+'/delete/"><button class="textbtn danger">Delete</button></form></div>';
}
function page(title,content,body,ownerLabel,isAdmin) {
  const parser = new HTMLRewriter()
    .on(".account-tools .avatar",{element:e=>{e.setInnerContent(ownerLabel.slice(0,1));e.setAttribute("title",ownerLabel);}})
    .on('.account-tools form',{element:e=>e.replace('<a class="tool" href="/signout-with-chatgpt?return_to=%2F" target="_top" aria-label="Sign out">↪</a>',{html:true})})
    .on("title",{element:e=>e.setInnerContent(title+" · AI Motion Studio")});
  if (isAdmin) parser.on(".account-tools .avatar", {element:e=>e.before(
    '<a class="tool" href="/admin/" aria-label="Admin panel" title="Admin panel"><svg aria-hidden="true" class="ic"><use href="#i-admin"/></svg></a>',
    {html:true}
  )});
  if(content!==null) {
    parser.on("main.canvas",{element:e=>e.replace('<main class="canvas"><header class="page-head"><h1>'+esc(title)+'</h1></header>'+content+'</main>',{html:true})});
    parser.on(".studio-nav a",{element:e=>{e.removeAttribute("aria-current");if(e.getAttribute("href")===(title==="Generation history"?"/history/":title==="Prompt library"?"/prompts/":""))e.setAttribute("aria-current","page");}});
  }
  return parser.transform(html(body));
}
async function app(request,env) {
  const url=new URL(request.url),p=url.pathname;
  const owner=request.headers.get("oai-authenticated-user-id");
  if(!owner) return html('<!doctype html><html lang="en"><title>AI Motion Studio</title><h1>AI Motion Studio</h1><a href="/signin-with-chatgpt?return_to=%2F" target="_top">Sign in with ChatGPT</a></html>');
  const email=request.headers.get("oai-authenticated-user-email");
  const label=email||"Studio member";
  const isAdmin=Boolean(email && env.STUDIO_ADMIN_EMAIL && email.toLowerCase()===env.STUDIO_ADMIN_EMAIL.toLowerCase());
  if(p.startsWith("/static/studio/"))return binary(p,request);
  const stmt=(sql,...args)=>env.DB.prepare(sql).bind(owner,...args);
  const findJob=id=>stmt("SELECT * FROM jobs WHERE owner=? AND id=?",id).first();
  const findPrompt=id=>stmt("SELECT * FROM prompts WHERE owner=? AND id=?",id).first();
  const go=path=>Response.redirect(new URL(path,url).href,303);
  const render=(title,content)=>page(title,content,workspace,label,isAdmin);
  if(p==="/admin/") {
    if(!isAdmin)return new Response("Not found",{status:404});
    return handleProviderAdmin(request,env,owner,stmt,render,go);
  }
  if(request.method==="POST") {
    if(request.headers.get("origin")!==url.origin)return json({error:"Reload the page and try again."},403);
    if(Number(request.headers.get("content-length"))>12*1024*1024)return json({error:"Choose an image up to 10 MB."},413);
    const form=await request.formData(), val=k=>String(form.get(k)||"").trim();
    if(p==="/generate/") {
      const id=val("request_id"),prompt=val("prompt"),ratio=val("ratio"),resolution=val("resolution"),duration=Number(val("duration")),file=form.get("image");
      if(!uuid(id)||!prompt||!["portrait","landscape"].includes(ratio)||!["720p","1080p"].includes(resolution)||![5,10,15].includes(duration)||val("model")!=="kling")return json({error:"Check the prompt and video settings."},400);
      if(await findJob(id))return json({id});
      if(!(file instanceof File)||!file.size||file.size>10485760)return json({error:"Choose a JPG, PNG, or WebP image up to 10 MB."},400);
      const head=new Uint8Array(await file.slice(0,12).arrayBuffer());
      const sig=String.fromCharCode(...head);
      if(!(head[0]===255&&head[1]===216&&head[2]===255 || sig.startsWith("\x89PNG\r\n\x1a\n") || sig.startsWith("RIFF")&&sig.slice(8)==="WEBP"))return json({error:"Unsupported image format."},400);
      await stmt("INSERT OR IGNORE INTO jobs (owner,id,prompt,ratio,resolution,duration,created) VALUES(?,?,?,?,?,?,?)",id,prompt,ratio,resolution,duration,Date.now()).run();
      return json({id});
    }
    const edit=p.match(/^\/prompts\/([a-f0-9-]+)\/$/);
    if(p==="/prompts/new/"||edit) {
      const id=edit?edit[1]:crypto.randomUUID(),title=val("title"),category=val("category"),body=val("body");
      if(!title||title.length>100||category.length>80||!body)return json({error:"Enter a title and prompt."},400);
      if(edit){if(!await findPrompt(id))return new Response("Not found",{status:404});await stmt("UPDATE prompts SET title=?2,category=?3,body=?4,updated=?5 WHERE owner=?1 AND id=?6",title,category,body,Date.now(),id).run();}
      else await stmt("INSERT INTO prompts (owner,id,title,category,body,updated) VALUES(?,?,?,?,?,?)",id,title,category,body,Date.now()).run();
      return request.headers.get("x-requested-with")==="XMLHttpRequest"?json({id,title,body}):go("/prompts/");
    }
    const del=p.match(/^\/(history|prompts)\/([a-f0-9-]+)\/delete\/$/);
    if(del){await stmt("DELETE FROM "+(del[1]==="history"?"jobs":"prompts")+" WHERE owner=? AND id=?",del[2]).run();return go("/"+del[1]+"/");}
    return new Response("Not found",{status:404});
  }
  if(!["GET","HEAD"].includes(request.method))return new Response(null,{status:405});
  const media=p.match(/^\/media\/([a-f0-9-]+)\/(video|download)\/$/),poll=p.match(/^\/jobs\/([a-f0-9-]+)\/$/);
  if(media||poll){const j=await findJob((media||poll)[1]);if(!j)return json({error:"Not found"},404);if(poll)return json({status:state(j),error:""});
    if(state(j)!=="completed")return json({error:"Processing"},409);
    return binary("/samples/"+j.ratio+"-"+j.duration+"-"+j.resolution+".mp4",request,media[2]==="download"?"simulation-"+j.id+".mp4":null);}
  if(p==="/settings/")return render("Account settings",'<section class="panel form-panel"><h2>ChatGPT account</h2><p>'+esc(label)+'</p><p>Your prompts and simulation history are saved privately on this Site. Uploaded source images are discarded after validation.</p>'+(isAdmin?'<a class="ghost" href="/admin/">API configuration</a>':'')+'</section>');
  const edit=p.match(/^\/prompts\/([a-f0-9-]+)\/$/);
  if(edit||p==="/prompts/new/"){
    const item=edit?await findPrompt(edit[1]):{};
    if(!item)return new Response("Not found",{status:404});
    return render(edit?"Edit prompt":"Save prompt",'<form method="post" class="panel form-panel"><label>Title<input required maxlength="100" name="title" value="'+esc(item.title)+'"></label><label>Category (optional)<input maxlength="80" name="category" value="'+esc(item.category)+'"></label><label>Prompt<textarea required name="body">'+esc(item.body)+'</textarea></label><button class="primary">Save prompt</button></form>');
  }
  if(p==="/history/"||p==="/prompts/"){
    const q=url.searchParams.get("q")||"",index=Math.min(100000,Math.max(0,parseInt(url.searchParams.get("page"))||0)),history=p==="/history/";
    const sql=history?"SELECT * FROM jobs WHERE owner=? AND instr(lower(prompt),lower(?))>0 ORDER BY created DESC":"SELECT * FROM prompts WHERE owner=? AND instr(lower(title||' '||category||' '||body),lower(?))>0 ORDER BY updated DESC";
    const rows=(await stmt(sql+" LIMIT 13 OFFSET ?",q,index*12).all()).results;
    const cards=rows.slice(0,12).map(r=>history?'<article class="panel card-body"><small>Simulation · '+details(r)+' · '+state(r)+'</small><p>'+esc(r.prompt)+'</p>'+jobActions(r)+'</article>':'<article class="panel card-body"><small>'+esc(r.category||"Uncategorized")+'</small><h2>'+esc(r.title)+'</h2><p id="p-'+r.id+'">'+esc(r.body)+'</p><div class="actions"><a class="ghost" href="/?apply='+r.id+'">Apply</a><a class="textbtn" href="/prompts/'+r.id+'/">Edit</a><button class="textbtn" data-copy="#p-'+r.id+'">Copy</button><form method="post" action="/prompts/'+r.id+'/delete/" data-confirm="Delete this prompt?"><button class="textbtn danger">Delete</button></form></div></article>').join("");
    const link=(n,t)=>'<a class="ghost" href="?page='+n+'&amp;q='+encodeURIComponent(q)+'">'+t+'</a>';
    return render(history?"Generation history":"Prompt library",'<form class="filters"><input aria-label="Search" name="q" type="search" placeholder="Search" value="'+esc(q)+'"><button class="ghost">Search</button>'+(!history?'<a class="primary" href="/prompts/new/">Add prompt</a>':'')+'</form><div class="gallery">'+(cards||'<div class="panel blank"><h2>No results yet</h2><a class="ghost" href="/">Open studio</a></div>')+'</div><nav class="pager">'+(index?link(index-1,"Previous"):"")+(rows.length>12?link(index+1,"Next"):"")+'</nav>');
  }
  if(p!=="/")return new Response("Not found",{status:404});
  const recent=(await stmt("SELECT * FROM jobs WHERE owner=? ORDER BY created DESC LIMIT 4").all()).results;
  const prompts=(await stmt("SELECT title,body FROM prompts WHERE owner=? ORDER BY updated DESC LIMIT 100").all()).results;
  const viewed=url.searchParams.get("view"),selected=viewed?await findJob(viewed):recent[0];
  const reuse=url.searchParams.has("reuse")?await findJob(url.searchParams.get("reuse")):null;
  const prompt=url.searchParams.has("apply")?await findPrompt(url.searchParams.get("apply")):null;
  const rewrite=new HTMLRewriter().on("#prompt",{element:e=>e.setInnerContent(prompt?.body||reuse?.prompt||"")})
   .on("#prompt-list",{element:e=>e.append(prompts.map(p=>'<option value="'+esc(p.body)+'">'+esc(p.title)+'</option>').join(""),{html:true})});
  if(reuse)rewrite.on("#generation input[type=radio]",{element:e=>{if(String(reuse[e.getAttribute("name")])===e.getAttribute("value"))e.setAttribute("checked","");else e.removeAttribute("checked");}});
  if(recent.length)rewrite.on(".recent .empty-line",{element:e=>e.replace(recent.map(j=>'<a class="recent-item" href="/?view='+j.id+'"><span><b>'+esc(j.prompt.slice(0,56))+'</b><small>Simulation · '+details(j)+'</small></span></a>').join(""),{html:true})});
  if(selected){
    const status=state(selected);
    const preview=status==="completed"?'<video class="player '+selected.ratio+'" controls playsinline preload="metadata" src="/media/'+selected.id+'/video/"></video>':'<div class="screen"><div class="screen-caption"><b>Preparing sample video…</b></div></div>';
    rewrite.on(".preview",{element:e=>e.setInnerContent('<header class="panel-head"><h2>Preview</h2><span class="status">'+status+'</span></header>'+preview+'<div id="selected-job" class="preview-details" data-id="'+selected.id+'" data-status="'+status+'"><small>Simulation · '+details(selected)+'</small><p id="job-prompt">'+esc(selected.prompt)+'</p><div class="actions">'+(status==="completed"?'<a class="ghost" href="/media/'+selected.id+'/download/">MP4</a>':'')+'<a class="ghost" href="/?reuse='+selected.id+'">Reuse settings</a><button class="ghost" data-copy="#job-prompt">Copy prompt</button></div></div>',{html:true})});
  }
  return rewrite.transform(page("Video studio",null,workspace.replaceAll("REQUEST_UUID",crypto.randomUUID()),label,isAdmin));
}
export default {async fetch(request,env){try{return await app(request,env);}catch(error){console.error(error.name, "Studio request failed");return json({error:"The studio could not complete this request."},500);}}};
