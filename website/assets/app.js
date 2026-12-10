'use strict';
const cards = [...document.querySelectorAll('#examples article')];
const ui = Object.fromEntries(['kind','category','language','search','tags','definitions','comparison','count'].map(id => [id,document.getElementById(id)]));
const languages = {san:'Sanskrit',hin:'Hindi',kan:'Kannada',mar:'Marathi',ben:'Bengali',mal:'Malayalam'};
const kindNames={dependency:'Dependency',morphology:'Morphology',sentence_meaning:'Sentence meaning',sentence_structure:'Sentence structure',voice:'Voice',token:'Token types'};
const registry = new Map();
function key(kind, category, tag) { return JSON.stringify([kind, category, tag]); }
for (const card of cards) {
  const {kind,category,tag} = card.dataset;
  const id = key(kind,category,tag);
  if (!registry.has(id)) registry.set(id,{id,kind,category,tag,title:card.querySelector('h2').textContent,description:'',cards:[]});
  registry.get(id).cards.push(card);
}
for (const row of document.querySelectorAll('#catalog-source tbody tr')) {
  const [id,category,tag,title,description] = [...row.cells].map(cell=>cell.textContent);
  const kind=row.dataset.kind || 'morphology';
  const entryKey=key(kind,category,tag);
  if (!registry.has(entryKey)) registry.set(entryKey,{id:entryKey,kind,category,tag,title,description,code:row.dataset.code||'',cards:[]});
  else {registry.get(entryKey).description=description;registry.get(entryKey).code=row.dataset.code||'';}
}
const entries=[...registry.values()];
ui.kind.value='dependency';
const selections=Object.fromEntries(Object.keys(kindNames).map(kind=>[kind,new Set()]));
let selected=selections[ui.kind.value];
function activateTagset(kind) {
  ui.kind.value=kind;
  selected=selections[kind];
}
for (const [code,name] of Object.entries(languages)) ui.language.add(new Option(name,code));
function categories() {
  const names=[...new Set(entries.filter(e=>e.kind===ui.kind.value).map(e=>e.category))];
  ui.category.replaceChildren(new Option('All categories',''),...names.map(name=>new Option(name,name)));
  chooseTags();
}
function categoryEntries() { return entries.filter(e=>e.kind===ui.kind.value && (!ui.category.value || e.category===ui.category.value)); }
function chooseTags() {
  const candidates=categoryEntries();
  ui.tags.replaceChildren();
  const query=ui.search.value.trim().toLocaleLowerCase();
  for (const entry of candidates) {
    if(query && !`${entry.tag} ${entry.title} ${entry.code||''}`.toLocaleLowerCase().includes(query)) continue;
    const label=document.createElement('label');label.className='tag-option';
    const checkbox=document.createElement('input');checkbox.type='checkbox';checkbox.checked=selected.has(entry.id);
    checkbox.addEventListener('change',()=>{if(checkbox.checked)selected.add(entry.id);else selected.delete(entry.id);render();});
    label.append(checkbox,document.createTextNode(entry.tag===entry.title?entry.tag:`${entry.tag} · ${entry.title}`));
    ui.tags.append(label);
  }
  render();
}
function cell(tag,text) { const element=document.createElement(tag); element.textContent=text; return element; }
function render() {
  const chosen=[...selected].map(id=>registry.get(id)).filter(entry=>entry && entry.kind===ui.kind.value);
  const selection=document.getElementById('selected-tags');
  selection.replaceChildren();
  for(const entry of chosen) {
    const chip=document.createElement('button');chip.type='button';chip.className='selected-tag';
    chip.textContent=`${entry.category}: ${entry.tag} ×`;
    chip.setAttribute('aria-label',`Remove ${entry.tag} from comparison`);
    chip.addEventListener('click',()=>{selected.delete(entry.id);chooseTags();});
    selection.append(chip);
  }
  document.getElementById('clear-selection').hidden=!chosen.length;
  ui.definitions.replaceChildren(); ui.comparison.replaceChildren();
  for(const entry of chosen) {
    const section=document.createElement('section'); section.className='definition';
    section.append(cell('h2',entry.tag===entry.title?entry.tag:`${entry.tag} · ${entry.title}`));
    if(entry.description) section.append(cell('p',entry.description));
    ui.definitions.append(section);
  }
  if(!chosen.length) {ui.count.textContent='Select one or more tags above.';return;}
  const table=document.createElement('table'); table.className='comparison';
  const thead=table.createTHead(); const heading=thead.insertRow(); heading.append(cell('th','Language'));
  chosen.forEach(e=>{const th=cell('th',e.tag);th.append(cell('small',`${kindNames[e.kind]} · ${e.category}`));heading.append(th);});
  const tbody=table.createTBody(); let exampleCount=0;
  for(const [code,name] of Object.entries(languages)) {
    if(ui.language.value && ui.language.value!==code) continue;
    const row=tbody.insertRow(); row.append(cell('th',name));
    for(const entry of chosen) {
      const td=row.insertCell(); const records=entry.cards.filter(c=>c.dataset.language===code);
      if(!records.length) td.append(cell('p','N/A'));
      for(const original of records) {
        const clone=original.cloneNode(true); clone.removeAttribute('id');
        clone.querySelectorAll('[id]').forEach(e=>e.removeAttribute('id'));
        clone.querySelector('.eyebrow')?.remove();clone.querySelector('h2')?.remove();clone.querySelector('.tag')?.remove();
        td.append(clone);
        if(original.dataset.hasExample==='true') exampleCount++;
      }
    }
  }
  ui.comparison.append(table);
  ui.count.textContent=`${chosen.length} ${chosen.length===1?'tag':'tags'} · ${exampleCount} examples`;
}
function showView(view) {
  document.getElementById('compare-view').hidden=view!=='compare';
  document.getElementById('all-tags-view').hidden=view!=='all';
  for(const button of document.querySelectorAll('[data-view]')) {
    const active=button.dataset.view===view;
    button.classList.toggle('active',active);button.setAttribute('aria-pressed',String(active));
  }
}
function renderAllTags() {
  const query=document.getElementById('list-search').value.trim().toLocaleLowerCase();
  const kind=document.getElementById('list-kind').value;
  const matching=entries.filter(e=>(!kind||e.kind===kind)&&(!query||`${e.category} ${e.tag} ${e.title} ${e.description} ${e.code||''}`.toLocaleLowerCase().includes(query)))
    .sort((a,b)=>a.kind.localeCompare(b.kind)||a.category.localeCompare(b.category)||a.tag.localeCompare(b.tag));
  const table=document.createElement('table');table.className='tag-list';
  const heading=table.createTHead().insertRow();
  for(const title of ['Tagset','Category','Tag','English name','Description',''])heading.append(cell('th',title));
  const body=table.createTBody();
  for(const entry of matching) {
    const row=body.insertRow();
    row.append(cell('td',kindNames[entry.kind]),cell('td',entry.category),cell('td',entry.tag),cell('td',entry.title===entry.tag?'—':entry.title),cell('td',entry.description||'—'));
    if(entry.code) row.cells[2].append(cell('small',entry.code));
    const action=row.insertCell();const button=cell('button','');button.type='button';button.className='list-compare';
    button.setAttribute('aria-label',`View ${entry.tag} examples and add to comparison`);
    button.title='View examples and add to comparison';
    const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
    svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('aria-hidden','true');
    svg.setAttribute('fill','none');svg.setAttribute('stroke','currentColor');svg.setAttribute('stroke-width','1.8');
    const outline=document.createElementNS(svg.namespaceURI,'path');outline.setAttribute('d','M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7Z');
    const pupil=document.createElementNS(svg.namespaceURI,'circle');pupil.setAttribute('cx','12');pupil.setAttribute('cy','12');pupil.setAttribute('r','3');
    svg.append(outline,pupil);button.append(svg,document.createTextNode('View'));
    button.addEventListener('click',()=>{
      activateTagset(entry.kind);selected.add(entry.id);categories();ui.category.value=entry.category;ui.search.value='';chooseTags();showView('compare');
    });action.append(button);
  }
  document.getElementById('all-tags-table').replaceChildren(table);
  document.getElementById('list-count').textContent=`${matching.length} tags`;
}
for(const button of document.querySelectorAll('[data-view]'))button.addEventListener('click',()=>showView(button.dataset.view));
for(const id of ['list-kind','list-search'])document.getElementById(id).addEventListener('input',renderAllTags);
renderAllTags();
function revealHash() {
  let id;try{id=decodeURIComponent(location.hash.slice(1));}catch{return;}
  const card=cards.find(c=>c.id===id);if(!card)return;
  showView('compare');
  activateTagset(card.dataset.kind);categories();ui.category.value=card.dataset.category;
  selected.clear();selected.add(key(card.dataset.kind,card.dataset.category,card.dataset.tag));
  ui.search.value='';ui.language.value=card.dataset.language;chooseTags();
  ui.comparison.scrollIntoView();
}
document.getElementById('examples').hidden=true;
document.getElementById('catalog-source').hidden=true;
ui.kind.addEventListener('change',()=>{activateTagset(ui.kind.value);ui.search.value='';categories();});
ui.category.addEventListener('change',()=>{ui.search.value='';chooseTags();});
ui.language.addEventListener('change',render);
ui.search.addEventListener('input',()=>chooseTags());
window.addEventListener('hashchange',revealHash);
for(const kind of Object.keys(kindNames)) {
  const initial=entries.find(e=>e.kind===kind);
  if(initial)selections[kind].add(initial.id);
}
document.getElementById('clear-selection').addEventListener('click',()=>{selected.clear();chooseTags();});
categories();revealHash();
