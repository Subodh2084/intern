'use strict';
const $=id=>document.getElementById(id), val=id=>$(id).value.trim(), gqlMode=()=>$('mode').value==='graphql';
let token='', currentUser=null;
const userFields='id name email role', taskFields='id title description status priority dueDate projectId ownerId createdAt updatedAt', projectFields='id name description';
function notice(s){$('notice').textContent=s;}
function mask(v){if(Array.isArray(v))return v.map(mask);if(v&&typeof v==='object')return Object.fromEntries(Object.entries(v).map(([k,x])=>[k,/password|token|authorization/i.test(k)?'[masked]':mask(x)]));return v;}
async function call(url,method='GET',body,auth=true){
  const headers={'Content-Type':'application/json'};if(auth&&token)headers.Authorization='Bearer '+token;
  const started=performance.now();
  let res, data;try{res=await fetch(url,{method,headers,...(body===undefined?{}:{body:JSON.stringify(body)})});const raw=await res.text();try{data=JSON.parse(raw);}catch{data=raw;}}
  catch(e){$('log').textContent=method+' '+url+'\nNetwork error: '+e.message;throw Error('Connection failed. Check URL, API process and CORS.');}
  // Raw response is masked recursively; non-JSON body is not printed to avoid exposing secrets.
  $('log').textContent=method+' '+url+'\nHTTP '+res.status+' · '+Math.round(performance.now()-started)+' ms\n'+JSON.stringify(typeof data==='string'?'[Non-JSON response]':mask(data),null,2);
  if(!res.ok)throw Error(data?.error?.message||data?.detail?.message||'HTTP '+res.status);if(data?.errors?.length)throw Error(data.errors.map(x=>x.message).join('; '));
  notice('Request completed: HTTP '+res.status);return data;
}
function rest(path,method='GET',body,auth=true){return call(val('base').replace(/\/$/,'')+path,method,body,auth);}
async function graph(query,variables={},auth=true){return (await call(val('gql'),'POST',{query,variables},auth)).data;}
function run(fn){return async e=>{e?.preventDefault();try{await fn(e);}catch(err){notice(err.message);}};}
function bind(id,fn){$(id).onclick=run(fn);}
function setSession(payload){if(!payload?.token||!payload?.user)throw Error('Auth response must include token and user (see API contract).');token=payload.token;currentUser=payload.user;$('session').value=currentUser.name+' ('+currentUser.role+')';}
$('auth').onsubmit=run(async e=>{const action=e.submitter?.value||'login';const input={email:val('email'),password:$('password').value};if(action==='register')input.name=val('name');const result=await rest('/auth/'+action,'POST',input,false);setSession(result);$('password').value='';notice('Signed in as '+currentUser.name);});
bind('health',()=>rest('/health','GET',undefined,false));bind('logout',()=>{token='';currentUser=null;$('session').value='Signed out';$('rows').replaceChildren();$('projectOptions').replaceChildren();$('projectList').textContent='';$('log').textContent='Session cleared.';notice('Token cleared.');});bind('me',()=>graph(`query{me{${userFields}}}`));
async function loadProjects(){const p=gqlMode()?(await graph(`query{getProjects{${projectFields}}}`)).getProjects:await rest('/projects');$('projectOptions').replaceChildren(...p.map(x=>{let o=document.createElement('option');o.value=x.id;o.label=x.name;return o;}));$('projectList').textContent=p.map(x=>x.id+' — '+x.name).join(' | ')||'No projects.';}
bind('projects',loadProjects);$('projectForm').onsubmit=run(async()=>{await rest('/projects','POST',{name:val('projectName'),description:val('projectDesc')});$('projectForm').reset();await loadProjects();});
function fill(t){for(const k of ['title','description','status','priority','dueDate','projectId'])$(k).value=t[k]??'';$('taskId').value=t.id;}
function idRequired(){const id=val('taskId');if(!id)throw Error('Enter a task ID first.');return id;}
function taskInput(){return {title:val('title'),description:val('description'),status:val('status'),priority:val('priority'),dueDate:val('dueDate')||null,projectId:val('projectId')};}
$('taskForm').onsubmit=run(async()=>{const id=val('taskId'),input=taskInput();let t;if(gqlMode()&&!id)t=(await graph(`mutation($input:TaskInput!){createTask(input:$input){${taskFields}}}`,{input})).createTask;else t=await rest(id?'/tasks/'+encodeURIComponent(id):'/tasks',id?'PUT':'POST',input);fill(t);notice('Task saved: '+t.id+' — load tasks to refresh list.');});
bind('clear',()=>{$('taskForm').reset();$('taskId').value='';});bind('changeStatus',async()=>{const id=idRequired(),status=val('status');const t=await rest('/tasks/'+encodeURIComponent(id),'PUT',{status});fill(t);});bind('delete',async()=>{const id=idRequired();if(!confirm('Delete task '+id+'?'))return;await rest('/tasks/'+encodeURIComponent(id),'DELETE');$('taskForm').reset();notice('Task deleted; refresh the list to verify.');});
async function loadTasks(){const status=val('filter')||null,limit=Number(val('limit')),offset=Number(val('offset'));let list;
if(gqlMode()){list=(await graph(`query($limit:Int,$offset:Int,$status:String){getTasks(limit:$limit,offset:$offset,status:$status){${taskFields}}}`,{limit,offset,status})).getTasks;}else{const p=new URLSearchParams({limit,offset});if(status)p.set('status',status);list=await rest('/tasks?'+p);}
$('rows').replaceChildren();for(const t of list){let tr=document.createElement('tr');for(const v of [t.id,t.title,t.status,t.priority,t.ownerId]){let td=document.createElement('td');td.textContent=v;tr.append(td);}let td=document.createElement('td'),b=document.createElement('button');b.className='secondary';b.textContent='Select';b.onclick=()=>{fill(t);notice('Selected '+t.id);};td.append(b);tr.append(td);$('rows').append(tr);}if(!list.length){const tr=document.createElement('tr'),td=document.createElement('td');td.colSpan=6;td.textContent='No matching tasks.';tr.append(td);$('rows').append(tr);}}
bind('load',loadTasks);bind('detail',async()=>{const id=idRequired();const t=await rest('/tasks/'+encodeURIComponent(id));fill(t);});bind('unauth',()=>gqlMode()?graph('query{me{id}}',{},false):rest('/tasks','GET',undefined,false));bind('raw',()=>graph($('rawQuery').value,JSON.parse(val('variables')||'{}')));
