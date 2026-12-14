const box = document.querySelector('input[type=search]');
const results = document.querySelector('#results');
const root = document.body.dataset.root;
const normalize = text => text.normalize('NFC').toLowerCase().replace(/\s+/g,'');
let data;
async function search() {
  data ??= fetch(root+'index.json').then(r => {
    if (!r.ok) throw Error();
    return r.json();
  });
  let rows;
  try { rows = await data; }
  catch {
    data = null;
    results.hidden = false;
    results.textContent = '검색을 불러오지 못했습니다. 새로고침해 주세요.';
    return;
  }
  const q = normalize(box.value);
  results.replaceChildren();
  results.hidden = !q || document.activeElement !== box;
  if (results.hidden) return;
  const matches = [];
  for (const [name,path,body,group] of rows) {
    const title = normalize(name);
    const rank = title === q ? 0 : title.startsWith(q) ? 1 : title.includes(q) ? 2 :
      normalize(body).includes(q) ? (group === '용어집' ? 3 : 4) : 5;
    if (rank < 5) matches.push({name,path,group,rank});
  }
  matches.sort((a,b) => a.rank-b.rank);
  for (const item of matches) {
    const link = document.createElement('a');
    link.href = root+item.path;
    const group = document.createElement('small');
    group.textContent = item.group;
    link.append(group,item.name);
    results.append(link);
  }
  if (!matches.length) results.textContent = '일치하는 문서가 없습니다.';
}
box.addEventListener('input',search);
box.addEventListener('focus',search);
box.parentElement.addEventListener('focusout',e => {
  if (!box.parentElement.contains(e.relatedTarget)) results.hidden = true;
});
box.parentElement.addEventListener('keydown',e => {
  if (e.isComposing || results.hidden) return;
  const first = results.firstElementChild;
  if (e.key === 'Escape') { box.value = ''; box.focus(); results.hidden = true; }
  if (!first) return;
  if (e.key === 'Enter' && e.target === box) first.click();
  if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
    e.preventDefault();
    const down = e.key === 'ArrowDown';
    const next = e.target === box ? (down ? first : results.lastElementChild) :
      (down ? e.target.nextElementSibling : e.target.previousElementSibling);
    (next || box).focus();
  }
});
