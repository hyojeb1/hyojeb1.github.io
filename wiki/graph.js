(() => {
  const map = document.querySelector('.webmap');
  const nodes = [...map.querySelectorAll('a')];
  const edges = [...map.querySelectorAll('line')];
  const preview = document.querySelector('.preview');
  const domain = document.querySelector('.controls select');
  const query = document.querySelector('.controls input');
  const status = document.querySelector('#status');
  const list = document.querySelector('#neighbors');
  const name = node => node.getAttribute('aria-label');
  function highlight(node) {
    const visible = new Set();
    if (node) {
      const id = node.dataset.id;
      visible.add(id);
      for (const edge of edges) {
        const pair = edge.dataset.pair.split(' ');
        if (pair.includes(id)) pair.forEach(n => visible.add(n));
      }
    } else {
      for (const n of nodes) {
        if (preview || ((!domain.value || n.dataset.domain === domain.value) &&
            name(n).toLowerCase().includes(query.value.trim().toLowerCase()))) visible.add(n.dataset.id);
      }
    }
    for (const n of nodes) {
      n.classList.toggle('dim',!visible.has(n.dataset.id));
      n.classList.toggle('picked',n === node);
    }
    for (const edge of edges) {
      const pair = edge.dataset.pair.split(' ');
      edge.classList.toggle('dim',node ? !pair.includes(node.dataset.id) : !pair.every(id => visible.has(id)));
    }
    return nodes.filter(n => visible.has(n.dataset.id));
  }
  if (preview) {
    if (matchMedia('(max-width:760px)').matches) preview.open = false;
    for (const n of nodes) {
      for (const event of ['mouseenter','focus']) n.addEventListener(event,()=>highlight(n));
      for (const event of ['mouseleave','blur']) n.addEventListener(event,()=>highlight());
    }
    return;
  }
  function show(node) {
    const matches = highlight(node);
    status.textContent = node ? name(node)+' · '+node.dataset.domain+' · 연결 '+(matches.length-1)+'개'
      : matches.length+'개 문서 · 점을 선택하면 연결된 문서를 볼 수 있습니다.';
    list.replaceChildren();
    for (const n of node ? [node,...matches.filter(m=>m!==node)] : matches) {
      const a = document.createElement('a');
      a.href = n.getAttribute('href');
      a.textContent = name(n)+(n===node?' 열기 ↗':'');
      list.append(a);
    }
  }
  for (const n of nodes) n.addEventListener('click',event=>{
    if (event.ctrlKey || event.metaKey) return;
    event.preventDefault();
    show(n);
  });
  query.oninput = domain.onchange = ()=>show();
  let scale = 1;
  function zoom(value) {
    scale = Math.min(3,Math.max(.5,value));
    map.style.width = scale*Math.max(map.parentElement.clientWidth,map.viewBox.baseVal.width)+'px';
  }
  document.querySelector('#more').onclick = ()=>zoom(scale+.25);
  document.querySelector('#less').onclick = ()=>zoom(scale-.25);
  document.querySelector('#reset').onclick = ()=>{
    query.value = domain.value = '';
    map.parentElement.scrollTo(0,0);
    zoom(1);
    show();
  };
  zoom(1);
  const target = new URLSearchParams(location.search).get('doc');
  const selected = nodes.find(n => name(n) === target);
  show(selected);
  if (selected) selected.scrollIntoView({block:'center',inline:'center'});
})();
