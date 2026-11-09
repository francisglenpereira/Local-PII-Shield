'use strict';
const $ = id => document.getElementById(id);
let entities = [];
let selectedRange = null;
const cpSlice = (s,a,b) => Array.from(s).slice(a,b).join('');
const cpOffset = (s,utf16Offset) => Array.from(s.slice(0,utf16Offset)).length;
const utf16Offset = (s,cp) => Array.from(s).slice(0,cp).join('').length;
function msg(t) {$('status').textContent=t;}
function render() {
 const container=$('entities'); container.replaceChildren();
 entities.forEach((e,i)=>{
  const row=document.createElement('label');row.className='entity';
  const cb=document.createElement('input');cb.type='checkbox';cb.checked=e.accepted;
  cb.addEventListener('change',()=>{e.accepted=cb.checked;renderCount();});
  const kind=document.createElement('span');kind.className='type';kind.textContent=e.label;
  const value=document.createElement('code');value.textContent=cpSlice($('prompt').value,e.start,e.end);
  const source=document.createElement('span');source.className='source';source.textContent=e.source+' · '+Math.round(e.score*100)+'%';
  const remove=document.createElement('button');remove.className='secondary';remove.textContent='Remove';remove.type='button';remove.addEventListener('click',()=>{entities.splice(i,1);render();});
  row.append(cb,kind,value,source,remove);container.append(row);
 });
 if(!entities.length) container.textContent='No entities selected. Add a missed span manually if needed.';
 renderCount();
}
function renderCount(){ $('count').textContent=entities.filter(e=>e.accepted).length+' selected'; }
async function post(path,payload) {
 const response=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
 const data=await response.json();if(!response.ok)throw Error(data.error||'Request failed');return data;
}
$('analyze').addEventListener('click',async()=>{
 try{const data=await post('/analyze',{text:$('prompt').value});entities=data.entities.map(e=>({...e,accepted:true}));render();$('copy').disabled=true;msg('Detection complete. Review results: automatic recognition can miss personal data.');}
 catch(e){msg('Detection failed: '+e.message);}
});
$('prompt').addEventListener('select',()=>{selectedRange=[$('prompt').selectionStart,$('prompt').selectionEnd];});
$('prompt').addEventListener('input',()=>{entities=[];selectedRange=null;render();$('copy').disabled=true;$('output').textContent='Text changed. Run detection again.';});
function snapSelection(s,start,end) {
 if(!(Intl && Intl.Segmenter)) return [start,end];
 const seg=new Intl.Segmenter(undefined,{granularity:'grapheme'});
 const boundaries=[0,...Array.from(seg.segment(s),x=>x.index),s.length].sort((a,b)=>a-b);
 return [Math.max(...boundaries.filter(x=>x<=start)),Math.min(...boundaries.filter(x=>x>=end))];
}
$('add').addEventListener('click',()=>{
 const s=$('prompt').value;if(!selectedRange||selectedRange[0]===selectedRange[1])return msg('First select the exact missed text inside the prompt field.');
 const [a,b]=snapSelection(s,...selectedRange);
 const start=cpOffset(s,a),end=cpOffset(s,b);
 if(start>=end)return msg('Invalid selected span');
 entities.push({start,end,label:$('manual-label').value,score:1,source:'manual',accepted:true});render();msg('Manual span added. Review overlaps before sanitizing.');
});
$('sanitize').addEventListener('click',async()=>{
 try{const text=$('prompt').value;const chosen=entities.filter(e=>e.accepted).map(({start,end,label,score,source})=>({start,end,label,score,source}));
 const data=await post('/sanitize',{text,entities:chosen});$('output').textContent=data.sanitized;$('copy').disabled=false;msg(data.redaction_count+' spans redacted. Inspect the output before copying.');}
 catch(e){msg('Sanitization failed: '+e.message);}
});
$('copy').addEventListener('click',async()=>{try{await navigator.clipboard.writeText($('output').textContent);msg('Sanitized text copied. Clipboard history may retain it.');}catch(e){msg('Clipboard access denied. Select and copy the output manually.');}});
$('reset').addEventListener('click',()=>{$('prompt').value='';entities=[];selectedRange=null;render();$('output').textContent='No sanitized output yet.';$('copy').disabled=true;msg('Cleared visible fields.');});
// Code-point / UTF-16 conversion utility reserved for future highlighted spans.
window.__piiOffsets={cpOffset,utf16Offset};
