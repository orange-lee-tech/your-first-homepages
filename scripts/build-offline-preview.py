import base64, gzip, html as h, json, mimetypes, re, math
from pathlib import Path
from subprocess import run
from urllib.parse import unquote,urlsplit,urljoin
from lxml import html


WRAPPER_CSS = 'html,body{margin:0;height:100%;overflow:hidden}body{background:#172526;color:white;font:16px system-ui}iframe{display:block;border:0;width:100%;height:100%;background:white}#status{position:absolute;left:1rem;top:1rem}#status:empty{display:none}'
RUNTIME = r"""
const status=document.querySelector('#status'), frame=document.querySelector('iframe');
const bytes=Uint8Array.from(atob(document.querySelector('#archive').textContent), c=>c.charCodeAt(0));
async function start(){
 const data=JSON.parse(await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).text());
 let jump='';
 const go=()=>{
  const [location,anchor]=decodeURI(locationHash()).split('|');
  const route=Object.hasOwn(data.pages, location)?location:'/';
  jump=anchor||'';
  const doc=data.pages[route].replace(/<style data-offline-style="([^"]+)"><\/style>/g,(_,key)=>'<style>'+data.styles[key]+'</style>');
  frame.srcdoc=doc.replace(/data:application\/x-preview-asset,asset-(\d+)/g,(_,i)=>data.assets[Number(i)]);
  frame.dataset.route=route;
 };
 function locationHash(){return window.location.hash.slice(1)||'/';}
 frame.addEventListener('load',()=>{
  const doc=frame.contentDocument;
  if(!doc?.documentElement)return;
  status.textContent='';
  const jumpTo=id=>{
   const element=doc.getElementById(id);
   if(!element)return;
   if(element.tagName==='DETAILS')element.open=true;
   for(let details=element.closest('details');details;details=details.parentElement?.closest('details'))details.open=true;
   element.scrollIntoView();
  };
  if(jump)requestAnimationFrame(()=>jumpTo(jump));
  const selectRadarYear=year=>{
   if(year){
    doc.querySelectorAll('[data-radar-year]').forEach(b=>b.setAttribute('aria-pressed',String(b===year)));
    doc.querySelectorAll('[data-radar-panel]').forEach(panel=>panel.hidden=panel.dataset.radarPanel!==year.dataset.radarYear);
    doc.querySelector('#radar-heading').textContent=year.dataset.radarYear;
    doc.querySelector('#radar-current-state').textContent=year.dataset.radarYear===year.parentElement.dataset.currentYear?'当前':'历史';
   }
  };
  const sectionLinks=[...doc.querySelectorAll('[data-section-link]')];
  const updateSection=()=>{
   const view=doc.defaultView;
   const current=sectionLinks.findLast(link=>doc.getElementById(link.dataset.sectionLink)?.getBoundingClientRect().top<view.innerHeight*.50);
   if(current){
    sectionLinks.forEach(link=>link.classList.toggle('is-active',link===current));
    doc.body.classList.toggle('is-paper-chapter',current.dataset.sectionLink==='archive');
   }
   const rail=doc.getElementById('rail-progress');
   if(rail)rail.style.height=100*view.scrollY/Math.max(1,doc.documentElement.scrollHeight-view.innerHeight)+'%';
  };
  if(sectionLinks.length){updateSection();doc.defaultView.addEventListener('scroll',updateSection,{passive:true});}
  const closeTimelineEvents=()=>{
   doc.querySelectorAll('.timeline-event.is-open').forEach(item=>{
    item.classList.remove('is-open');
    item.querySelector('.event-node').setAttribute('aria-expanded','false');
   });
  };
  doc.addEventListener('keydown',e=>{
   if(e.key!=='Escape')return;
   const open=doc.querySelector('.timeline-event.is-open');
   closeTimelineEvents();
   open?.querySelector('.event-node').focus();
  });
  doc.addEventListener('click',e=>{
   const target=e.target.closest('a[data-offline-route]');
   if(target){
    e.preventDefault();
    const next=target.dataset.offlineRoute, anchor=target.dataset.offlineAnchor;
    if(next===frame.dataset.route && anchor){jumpTo(anchor);return;}
    window.location.hash=encodeURI(next+(anchor?'|'+anchor:''));
    return;
   }
   selectRadarYear(e.target.closest('[data-radar-year]'));
   const event=e.target.closest('.timeline-event');
   if(!e.target.closest('.event-detail')){
    const wasOpen=event?.classList.contains('is-open');
    closeTimelineEvents();
    if(event&&!wasOpen){
     event.classList.add('is-open');
     event.querySelector('.event-node').setAttribute('aria-expanded','true');
     selectRadarYear(doc.querySelector('[data-radar-year="'+event.dataset.year+'"]'));
     doc.querySelector('#timeline-link-message').textContent='已联动能力雷达 · '+event.dataset.year;
    }
   }
   const filter=e.target.closest('[data-category]');
   if(filter && filter.closest('#projects-filters')){
    const buttons=doc.querySelectorAll('#projects-filters button');
    buttons.forEach(b=>{b.classList.toggle('is-active',b===filter);b.setAttribute('aria-pressed',String(b===filter));});
    doc.querySelectorAll('[data-preview-category]').forEach(card=>card.hidden=filter.dataset.category!=='all'&&card.dataset.previewCategory!==filter.dataset.category);
   }
   const media=e.target.closest('[data-media-src]');
   if(media){
    const img=media.querySelector('img');
    if(!img)return;
    let dialog=doc.querySelector('#offline-photo');
    if(!dialog){
     dialog=doc.createElement('dialog');dialog.id='offline-photo';
     dialog.innerHTML='<form method="dialog"><button aria-label="关闭图片">关闭</button></form><img style="max-width:80vw;max-height:76vh;display:block">';
     doc.body.append(dialog);
    }
    const photo=dialog.querySelector('img');photo.src=img.src;photo.alt=img.alt;
    dialog.querySelector('button').onclick=()=>dialog.close();
    dialog.showModal();
   }

  });
 });
 window.addEventListener('hashchange',go);
 go();
}
start().catch(()=>status.textContent='此浏览器无法读取预览，请用近期版本的 Edge 或 Chrome 打开。');
"""

personal_nav=[('/','首页'),('/projects.html','项目'),('/learning.html','学习'),('/capabilities.html','能力'),('/updates.html','动态')]
def esc(x):return h.escape(str(x),quote=True)
def zh(x):return esc(x.get('zh','') if isinstance(x,dict) else x)
def fill(doc,id,value):
 for el in doc.xpath('//*[@id=$id]',id=id):
  for c in list(el):el.remove(c)
  el.text=None
  for item in html.fragments_fromstring(value):
   if isinstance(item,str):el.text=(el.text or '')+item
   else:el.append(item)
def run_node(code, module, value):
 result = run(['node', '--input-type=module', '-e', code, str(module.resolve())],
              input=value, capture_output=True, text=True, encoding='utf-8', check=True)
 return result.stdout

def timeline_rows(events, root):
 return run_node("""
   import { readFileSync } from 'node:fs';
   import { pathToFileURL } from 'node:url';
   const { renderTimelineMarkup } = await import(pathToFileURL(process.argv[1]).href);
   const events = JSON.parse(readFileSync(0, 'utf8'));
   process.stdout.write(renderTimelineMarkup(events, {
     text: value => typeof value === 'string' ? value : value?.zh,
     href: value => value,
     detail: '查看详情',
   }));
 """, root / 'static/js/archive-timeline.mjs', json.dumps(events, ensure_ascii=False))

def markdown(text, root):
 return run_node("""
   import { readFileSync } from 'node:fs';
   import { runInNewContext } from 'node:vm';
   const context = {};
   runInNewContext(readFileSync(process.argv[1], 'utf8'), context);
   process.stdout.write(context.marked.parse(readFileSync(0, 'utf8')));
 """, root / 'static/js/marked.min.js', text)

def portal_cards(items):
 cards=[]
 for item in items:
  terms=''.join(f'<span class="cloud-term is-{esc(term["size"])}" style="left:{float(term["x"])}%;top:{float(term["y"])}%">{esc(term["text"])}</span>' for term in item['terms'])
  cards.append(f'<a class="portal-card portal-{esc(item["visual"])}" id="portal-{esc(item["id"])}" href="/{esc(item["target"])}"><span class="portal-motif" data-stamp="现场档案" aria-hidden="true"></span><span class="portal-card-inner"><span class="portal-copy"><h3>{zh(item["title"])}</h3><p>{zh(item["description"])}</p><span class="portal-meta"><strong>{zh(item["count"])}</strong><span>{esc(item["updated"])}</span></span></span><span class="portal-cloud" aria-hidden="true">{terms}</span></span></a>')
 return ''.join(cards)
def personal(doc,key,root):
 def load(k):return json.loads((root/f'content/generated/{k}.json').read_text())
 def record(it):
  images=''.join(f'<button type="button" data-media-src="yes"><img src="{esc(m["path"])}" alt="{zh(m["alt"])}" style="width:200px"></button>' for m in it.get('media',[]))
  extra=''.join(f'<li>{zh(x)}</li>' for x in it.get('actions',[]))
  result=''.join(f'<p>{zh(x)}</p>' for x in it.get('outcomes',[]))
  postlink='<p><a href="/post.html">阅读手记</a></p>' if it.get('relatedPost') else ''
  return f'<article class="portfolio-record" id="record-{it["id"]}"><h3>{zh(it["title"])}</h3><p>{zh(it["summary"])}</p><details><summary>展开完整记录</summary><p>{zh(it.get("context",""))}</p><ul>{extra}</ul>{result}{images}{postlink}</details></article>'
 for el in doc.xpath('//*[@data-archive-chrome]'):
  active_key='/updates.html' if key.startswith('/notes/') or key=='/post.html' else key
  links=''.join('<a href="'+link+'"'+(' aria-current="page"' if link==active_key else '')+'>'+label+'</a>' for link,label in personal_nav)
  el.set('class','unified-chrome')
  el.append(html.fragment_fromstring('<div class="subpage-shell unified-chrome-inner"><a href="/" class="unified-brand"><span class="unified-brand-mark" aria-hidden="true"></span>旷野档案馆</a><nav class="unified-nav" aria-label="站点导航">'+links+'</nav></div>'))
 records=load('records')['items']
 if key=='/':
  d=load('homepage');p=d['profile']
  status=doc.xpath('//*[@id="archive-state"]')
  if status:status[0].drop_tree()
  for id,k in [('profile-display-name','chineseName'),('profile-role','role'),('profile-thesis','thesis'),('profile-status','status'),('profile-phase','phase'),('profile-focus','focus')]:fill(doc,id,zh(p[k]))
  fill(doc,'archive-brand',zh(d['chrome']['brand']))
  def chart(year):
   caps=year['capabilities']
   def point(i,r):
    theta=-math.pi/2+i*math.tau/len(caps)
    return f'{300+r*math.cos(theta):.1f},{240+r*math.sin(theta):.1f}'
   grid=''.join('<polygon class="radar-grid" points="'+' '.join(point(i,r) for i in range(len(caps)))+'"></polygon>' for r in (33,66,99,132,165))
   shape='<polygon class="radar-shape" points="'+' '.join(point(i,c['level']*33) for i,c in enumerate(caps))+'"></polygon>'
   labels=''.join('<text x="'+point(i,203).split(',')[0]+'" y="'+point(i,203).split(',')[1]+'" fill="#e6e7df" text-anchor="middle" font-size="18">'+zh(c['name'])+'</text>' for i,c in enumerate(caps))
   return f'<div data-radar-panel="{year["year"]}"'+(' hidden' if year["year"]!=d['radar']['defaultYear'] else '')+'><svg class="radar-svg" viewBox="0 0 600 490" role="img" aria-label="五维能力雷达">'+grid+shape+labels+'</svg><p class="radar-summary">'+zh(year["snapshot"])+'</p></div>'
  radar=doc.xpath('//*[@id="radar-svg"]')[0]
  stage=radar.getparent()
  stage.remove(radar)
  for year in d['radar']['years']:
   stage.append(html.fragment_fromstring(chart(year)))
  fill(doc,'year-switch',''.join(f'<button type="button" data-radar-year="{year["year"]}" aria-pressed="{str(year["year"]==d["radar"]["defaultYear"]).lower()}">{year["year"]}</button>' for year in d['radar']['years']))
  doc.xpath('//*[@id="year-switch"]')[0].set('data-current-year',str(d['radar']['defaultYear']))
  fill(doc,'radar-current-state','当前')
  fill(doc,'identity-ports','<a href="mailto:hello@example.com">Email · hello@example.com</a>')
  fill(doc,'timeline-list',timeline_rows(d['timeline']['events'], root))
  fill(doc,'archive-portals',portal_cards(d['portals']))
 elif key=='/projects.html':
  catalog=load('projects')
  fill(doc,'projects-count',str(len(catalog['items'])))
  names={'all':'全部','engineering':'工程','research':'研究','software':'软件','active':'进行中','completed':'已完成','archived':'已归档'}
  categories=['all', *dict.fromkeys(it['category'] for it in catalog['items'])]
  buttons=[]
  for category in categories:
   active=category=='all'
   buttons.append(f'<button type="button" class="catalog-filter{" is-active" if active else ""}" data-category="{esc(category)}" aria-pressed="{str(active).lower()}">{esc(names.get(category,category))}</button>')
  fill(doc,'projects-filters',''.join(buttons))
  def project(it):
   category=it['category']
   tags=''.join(f'<span>{esc(tag)}</span>' for tag in it.get('tags',[]))
   return (f'<article class="archive-catalog-card" data-project-category="{esc(category)}" data-preview-category="{esc(category)}">'
           f'<div class="catalog-card-header"><span class="catalog-card-index">{esc(names.get(category,category))}</span><span>{esc(it.get("updated",""))}</span></div>'
           f'<h2>{zh(it["title"])}</h2><p>{zh(it["summary"])}</p><div class="project-tags">{tags}</div>'
           f'<div class="project-links"><a href="#record-{esc(it["id"])}">查看相关记录 →</a></div></article>')
  fill(doc,'projects-grid',''.join(project(it) for it in catalog['items']))
  fill(doc,'collaboration-grid',''.join(record(it) for it in records if 'projects' in it['pages']))
 elif key=='/learning.html':
  fill(doc,'interests-content',markdown((root/'contents/zh/interests.md').read_text(), root))
  fill(doc,'research-list',''.join(record(it) for it in records if 'learning' in it['pages']))
  fill(doc,'knowledge-grid',''.join(f'<article class="learning-card"><h3>{zh(it["title"])}</h3><p>{zh(it["summary"])}</p></article>' for it in load('knowledge')['items']))
 elif key=='/capabilities.html':
  capabilities=load('capabilities')['items']
  fill(doc,'capability-index',''.join(f'<a href="#{esc(it["id"])}">{zh(it["title"])}</a>' for it in capabilities))
  def capability(it):
   levels=''.join(f'<span class="level-chip{" is-primary" if item.get("primary") else ""}">{item["year"]} · 等级 {item["level"]}</span>' for item in it.get('levels',[]))
   tools=''.join(f'<span class="level-chip">{esc(tool)}</span>' for tool in it.get('tools',[]))
   evidence=''.join(f'<li><a href="/{esc(e["target"])}">{zh(e["text"])}</a></li>' for e in it['evidence'])
   return (f'<article class="capability-entry" id="{esc(it["id"])}"><div><h2>{zh(it["title"])}</h2></div>'
           f'<div><p class="capability-definition">{zh(it["definition"])}</p><div class="level-history">{levels}</div>'
           f'<div class="level-history">{tools}</div><ul class="evidence-list">{evidence}</ul></div></article>')
  fill(doc,'capability-list',''.join(capability(it) for it in capabilities))
  fill(doc,'honors-content',''.join(record(it) for it in records if it['pages']==['capabilities']))
 elif key=='/updates.html':
  manifest=load('content-index')
  groups=[]
  names=['现场图集','个人活动记录','平面与图表设计','工程项目与过程证据','学习与社区实践成果']
  for g in manifest['galleries'].values():
   groups.append([(g['directory']+'/'+name,'演示资料') for name in g['files']])
  for stream in ('engineering','achievement'):
   groups.append([(m['path'],m['alt']['zh']) for it in records for m in it.get('media',[]) if m.get('stream')==stream])
  def content(items,clone=False):
   return '<div class="offline-sequence"'+(' aria-hidden="true"' if clone else '')+'>'+''.join(f'<button class="media-item" type="button" data-media-src="yes"'+(' tabindex="-1"' if clone else '')+f'><img src="/{esc(path)}" alt="{esc(alt)}"></button>' for path,alt in items)+'</div>'
  gallery=''.join(f'<section class="media-row"><header class="media-row-header"><span class="media-row-index">{i+1:02d}</span><div><h3>{names[i]}</h3><p>虚构档案演示，可打开大图查看。</p></div></header><div class="offline-viewport"><div class="offline-track" style="--duration:{45+i*8}s;--direction:'+('reverse' if i%2 else 'normal')+f'">{content(items)}{content(items,True)}</div></div></section>' for i,items in enumerate(groups))
  gallery_css='<style>.offline-viewport{overflow:hidden}.offline-track{display:flex;width:max-content;animation:offline-marquee var(--duration) linear infinite;animation-direction:var(--direction)}.offline-sequence{display:flex;flex:none;gap:1rem;padding-right:1rem}.offline-track:hover,.offline-track:focus-within{animation-play-state:paused}@keyframes offline-marquee{to{transform:translateX(-50%)}}@media(prefers-reduced-motion:reduce){.offline-viewport{overflow:auto}.offline-track{animation:none}}</style>'
  doc.find('head').append(html.fragment_fromstring(gallery_css))
  posts=''.join(f'<a class="update-post-card" href="/notes/{esc(Path(m["file"]).stem)}.html"><time>{esc(m["date"])}</time><h3>{esc(m["title"])}</h3></a>' for m in manifest['posts']['zh'])
  fill(doc,'updates-stream','<section id="images" class="media-archive-section"><header class="media-archive-header"><h2>图片档案</h2><p>五组影像，记录从日常观察到项目交付的过程。</p></header><div class="media-rows">'+gallery+'</div></section><section id="documents" class="update-block documents-block"><header class="update-block-header"><h2>手记</h2></header><div class="post-card-grid">'+posts+'</div></section>')
 elif key.startswith('/notes/') or key=='/post.html':
  file=next((root/'posts/zh').glob('*field-note.md')) if key=='/post.html' else root/'posts/zh'/f'{Path(key).stem}.md'
  parts=file.read_text().split('---',2)
  title=re.search(r'title:\s*(.*?)\s*$',parts[1],re.M)[1].strip('"')
  fill(doc,'post-title',esc(title));fill(doc,'post-body',markdown(parts[2].strip(), root))
def pack(title,root,dest):
 keys=['/','/projects.html','/learning.html','/capabilities.html','/updates.html','/post.html']+['/notes/'+p.stem+'.html' for p in sorted((root/'posts/zh').glob('*.md'))]
 pages, styles={},{}
 assets, asset_ids=[],{}
 def asset(v,base):
  u=urlsplit(urljoin('https://offline.example'+base,v))
  p=root/unquote(u.path).lstrip('/')
  if u.netloc!='offline.example'or not p.is_file():return None
  if p not in asset_ids:
   asset_ids[p]=len(assets)
   assets.append('data:'+ (mimetypes.guess_type(p)[0] or 'application/octet-stream') +';base64,'+base64.b64encode(p.read_bytes()).decode())
  return 'data:application/x-preview-asset,asset-'+str(asset_ids[p])
 def inline_css(s,base):
  def sub(m):
   v=next(t for t in m.groups() if t is not None).strip()
   if v.startswith(('data:','#')):return m[0]
   return 'url("'+(asset(v,base)or'')+'")'
  s=re.sub(r'@import\s+(?:url\([^)]*\)|"[^"]*"|\'[^\']*\')[^;]*;', '',s,flags=re.I)
  return re.sub(r'url\(\s*(?:"([^"]*)"|\'([^\']*)\'|([^)]*?))\s*\)',sub,s,flags=re.I)
 for key in keys:
  p=root/(key.lstrip('/')+'index.html' if key.endswith('/') else key.lstrip('/'))
  if key.startswith('/notes/'):p=root/'post.html'
  doc=html.document_fromstring(p.read_text())
  personal(doc,key,root)
  for el in doc.xpath('//script|//noscript|//iframe|//base|//meta[@http-equiv]|//meta[@property]|//next-route-announcer'):
   el.drop_tree()
  for link in doc.xpath('//link'):
   href=link.get('href','')
   if link.get('rel')=='stylesheet' and href:
    csspath=urlsplit(urljoin('https://offline.example'+key,href)).path
    source=root/unquote(csspath).lstrip('/')
    if source.is_file():
     styles.setdefault(csspath,inline_css(source.read_text(),csspath));link.tag='style';link.attrib.clear();link.set('data-offline-style',csspath);continue
   link.drop_tree()
  for el in doc.xpath('//style[not(@data-offline-style)]'):el.text=inline_css(el.text or '',key)
  for el in doc.xpath('//*[@style]'):el.set('style',inline_css(el.get('style'),key))
  for el in doc.xpath('//*[@src or @srcset or @loading]'):
   for a in ['srcset','loading']:el.attrib.pop(a,None)
   if el.get('src'):
    v=asset(el.get('src'),key)
    if v:el.set('src',v)
    else:el.attrib.pop('src',None)
  for a in doc.xpath('//a[@href]'):
   original=a.get('href');u=urlsplit(urljoin('https://offline.example'+key,original))
   aliases={'/index.html':'/','/archive.html':'/','/gallery.html':'/updates.html','/posts.html':'/updates.html','/research.html':'/learning.html','/knowledge.html':'/learning.html'}
   k=aliases.get(u.path,u.path)
   if k not in keys and k+'/' in keys:k+='/'
   if u.netloc=='offline.example' and k in keys:
    a.set('data-offline-route',k);a.set('data-offline-anchor',u.fragment);a.set('href','#')
   elif u.netloc=='offline.example':a.attrib.pop('href',None)
   else:a.set('target','_blank');a.set('rel','noopener noreferrer')
  for el in doc.xpath('//*[@data-unified-language or contains(concat(" ",normalize-space(@class)," ")," archive-language ")]'):el.drop_tree()
  doc.find('head').append(html.fragment_fromstring('<style>[hidden]{display:none!important} #offline-photo::backdrop{background:#000b}</style>'))
  pages[key]='<!doctype html>'+html.tostring(doc,encoding='unicode',method='html')
 data=base64.b64encode(gzip.compress(json.dumps({'pages':pages,'styles':styles,'assets':assets},ensure_ascii=False).encode(), mtime=0)).decode()
 dest.parent.mkdir(parents=True,exist_ok=True)
 dest.write_text(f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>{WRAPPER_CSS}</style><div id="status" role="status">正在打开预览…</div><iframe title="{title}" sandbox="allow-same-origin allow-popups allow-popups-to-escape-sandbox"></iframe><script id="archive" type="application/octet-stream">{data}</script><script>{RUNTIME}</script></html>')
 print(dest,len(pages),dest.stat().st_size)

if __name__ == "__main__":
 import argparse
 parser = argparse.ArgumentParser(description="生成可离线双击打开的单文件 HTML")
 parser.add_argument("--root", type=Path, default=Path("."))
 parser.add_argument("--output", type=Path, default=Path("preview/homepage-preview.html"))
 args = parser.parse_args()
 pack("个人主页 · 离线预览", args.root, args.output)
