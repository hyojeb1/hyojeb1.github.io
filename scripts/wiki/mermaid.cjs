// stdin: [id, Mermaid 소스] JSON 배열 → stdout: SVG 문자열 JSON 배열. 생성 시점에만 쓴다.
const { chromium } = require('playwright-core');
const fs = require('fs');
const sources = JSON.parse(fs.readFileSync(0,'utf8'));
const font = fs.readFileSync(process.argv[2]).toString('base64');
(async () => {
  const browser = await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking']});
  try {
    const page = await browser.newPage();
    await page.route('**/*',route=>route.abort());
    await page.setContent(`<style>@font-face{font-family:'ONE Mobile';src:url(data:font/woff2;base64,${font})}</style>`);
    await page.addScriptTag({path:require.resolve('mermaid/dist/mermaid.min.js')});
    const svgs = await page.evaluate(async sources => {
      await document.fonts.load("16px 'ONE Mobile'");
      mermaid.initialize({startOnLoad:false,securityLevel:'strict',theme:'neutral',
        fontFamily:"'ONE Mobile', sans-serif",htmlLabels:false,flowchart:{htmlLabels:false,wrappingWidth:400}});
      const out = [];
      for (const [id,src] of sources) {
        const {svg} = await mermaid.render(id,src);
        const box = document.createElement('div');
        box.innerHTML = svg;
        const el = box.firstElementChild;
        // 화면 낭독기용: 그림 안 글자를 순서대로 모아 이름으로 쓴다.
        const words = [...el.querySelectorAll('text')].map(t=>[...t.querySelectorAll('.row')]
          .map(x=>x.textContent.trim()).join(' ') || t.textContent.trim()).filter(Boolean);
        // 원래 크기로 그린다. 좁은 화면에서는 그림 상자 안에서 가로로 스크롤한다.
        const [,,w,h] = el.getAttribute('viewBox').split(' ').map(Number);
        el.setAttribute('width',Math.ceil(w)); el.setAttribute('height',Math.ceil(h)); el.removeAttribute('style');
        el.setAttribute('role','img');
        el.setAttribute('aria-label','다이어그램: '+words.join(', '));
        out.push(el.outerHTML);
      }
      return out;
    }, sources);
    process.stdout.write(JSON.stringify(svgs));
  } finally {await browser.close();}
})().catch(e=>{console.error(e); process.exitCode=1});
