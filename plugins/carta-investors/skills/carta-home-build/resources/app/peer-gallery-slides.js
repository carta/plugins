// The slide ideas sample's slides at three levels, firm, fund and company, six each, on one
// illustrative data set: Northwind Labs is the same position in the firm, fund and company slides.
// A slide whose figures a data edit could break carries a `check` (a label and whether it holds);
// `PG_SLIDES_TIE` compares the figures the levels share. A slide's `svg` is drawn at 1280 by 720.
const PG_FUND_II = {
  name:'Fund II', vintage:2023, commit:150e6, called:84e6, distributed:6e6,
  cash:2.1e6, liab:1.4e6, netIrr:0.098, realCost:3.0e6, proceeds:6e6,
};
// Company, fund, sector, entry date, cost and fair value, in the firm portfolio's row format.
const PG_FUND_II_POSITIONS = [
  ['Northwind Labs','Fund II','SaaS','2023-05-15',9.0e6,16.2e6],['Lumen Health','Fund II','Fintech','2023-08-10',8.0e6,11.2e6],
  ['Quill AI','Fund II','Health','2023-11-02',7.5e6,6.0e6],['Harbor Bio','Fund II','Infrastructure','2024-02-20',10.0e6,13.0e6],
  ['Pine & Oar','Fund II','Consumer','2024-05-08',6.0e6,6.6e6],['Cobalt Robotics','Fund II','Infrastructure','2024-09-12',8.5e6,10.2e6],
  ['Fieldnote','Fund II','Security','2025-01-22',7.0e6,9.1e6],['Brightline','Fund II','Fintech','2025-06-03',6.5e6,6.5e6],
  ['Meridian Data','Fund II','Data and AI','2025-11-14',6.0e6,6.0e6],['Tern Systems','Fund II','Data and AI','2026-07-21',5.0e6,5.0e6],
];

const PG_SLIDE_LEVELS = (() => {
  const PG_FIRM = 'Great Basin Ventures', PG_COMPANY = 'Northwind Labs', PG_AS_OF = '2026-09-30';
  const esc = escHtml;
  const usd = v=>{const a=Math.abs(v), s=v<0?'-':''; if(a<1) return '$0'; return a>=1e6? s+'$'+(a/1e6).toFixed(1)+'M' : s+'$'+Math.round(a/1e3)+'K';};
  const xx = v=>v.toFixed(2)+'x', pct = v=>(v*100).toFixed(1)+'%', pct0 = v=>Math.round(v*100)+'%';
  const INK='#1d2329', MUTE='#6b7580', LINE='#e3e7ec', ACC='#2b59c3', ACC2='#9db5ec', NEG='#d9622b', GREY='#b9c1ca';
  const t = (x,y,s,o={})=>`<text x="${x}" y="${y}" font-family="Inter,system-ui,sans-serif" font-size="${o.size||16}" font-weight="${o.w||400}" fill="${o.c||INK}" text-anchor="${o.a||'start'}">${esc(s)}</text>`;
  const dnum = s=>Date.parse(s+'T00:00:00Z');
  const MON = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
  const dmon = s=>{const d=new Date(dnum(s)); return MON[d.getUTCMonth()]+' '+d.getUTCFullYear();};
  const dfull = s=>{const d=new Date(dnum(s)); return d.getUTCDate()+' '+dmon(s);};
  // The first day of the twelve months that end on `s`.
  const yearStart = s=>{const d=new Date(dnum(s)); d.setUTCFullYear(d.getUTCFullYear()-1); d.setUTCDate(d.getUTCDate()+1); return d.toISOString().slice(0,10);};
  const qlab = s=>{const d=new Date(dnum(s)); return 'Q'+(Math.floor(d.getUTCMonth()/3)+1)+' '+String(d.getUTCFullYear()).slice(2);};
  const PG_FRAME = (title, body, footer)=>`<svg viewBox="0 0 1280 720" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${esc(title)}"><rect width="1280" height="720" fill="#fff"/>`+
    t(64,92,title,{size:32,w:600})+`<line x1="64" y1="118" x2="1216" y2="118" stroke="${LINE}" stroke-width="2"/>`+body+
    t(64,684,footer+' · Source: Carta fund administration · Illustrative data',{size:13,c:MUTE})+t(1216,684,'As of '+dfull(PG_AS_OF),{size:13,c:MUTE,a:'end'})+'</svg>';
  const PG_LEVEL = (scope, OPTS, figures) => ({
    scope, asOf: dfull(PG_AS_OF), figures,
    slides: OPTS.map(o => ({ name: o.name, best: o.best, scope: o.scope, effort: o.effort, data: o.data, reported: !!o.reported, check: o.check || null, svg: o.fn() })),
  });
  return {
  firm: (() => {
    /* ---------------- illustrative data ---------------- */
    const FIRM = PG_FIRM;
    /* held positions: company, fund, sector, entry date, cost, fair value */
    const P = [
      ['Sable Cloud','Fund I','SaaS','2019-06-12',8.0e6,22.4e6],['Ledgerly','Fund I','Fintech','2019-10-03',7.0e6,12.6e6],
      ['Corvid Health','Fund I','Health','2020-03-18',9.0e6,6.3e6],['Kiln Infra','Fund I','Infrastructure','2020-08-25',6.0e6,13.2e6],
      ['Hearth Goods','Fund I','Consumer','2021-02-09',5.0e6,2.5e6],['Vantage Secure','Fund I','Security','2021-07-14',7.5e6,18.0e6],
      ...PG_FUND_II_POSITIONS,
      ['Northwind Labs','Opportunity Fund I','SaaS','2025-09-18',5.0e6,6.0e6],['Harbor Bio','Opportunity Fund I','Infrastructure','2025-12-09',4.0e6,4.4e6],
      ['Atlas Mind','Opportunity Fund I','Data and AI','2026-05-27',3.5e6,3.5e6]].map(([n,f,s,d,c,v])=>({n,f,s,d,c,v}));
    /* fund terms and capital activity; realized = cost and proceeds of exited positions */
    const FUNDS = [
      {name:'Fund I',vintage:2019,commit:100e6,called:92e6,distributed:88e6,cash:1.0e6,liab:0.5e6,netIrr:0.162,realCost:30.0e6,proceeds:88e6},
      {...PG_FUND_II},
      {name:'Opportunity Fund I',vintage:2025,commit:40e6,called:14e6,distributed:0,cash:0.6e6,liab:0.2e6,netIrr:null,realCost:0,proceeds:0}];
    FUNDS.forEach(f=>{const ps=P.filter(p=>p.f===f.name); f.cost=ps.reduce((a,p)=>a+p.c,0); f.fv=ps.reduce((a,p)=>a+p.v,0);
      f.nav=f.fv+f.cash-f.liab; f.tvpi=(f.nav+f.distributed)/f.called; f.dpi=f.distributed/f.called; f.gross=(f.fv+f.proceeds)/(f.cost+f.realCost);});
    const T = {cost:P.reduce((a,p)=>a+p.c,0), fv:P.reduce((a,p)=>a+p.v,0)};
    /* one row per company across funds */
    const CO = Object.values(P.reduce((m,p)=>{const r=m[p.n]||(m[p.n]={n:p.n,s:p.s,c:0,v:0,funds:new Set()}); r.c+=p.c; r.v+=p.v; r.funds.add(p.f); return m;},{}));
    const ASOF = PG_AS_OF, YAGO = yearStart(PG_AS_OF);

    const frame = (title, body) => PG_FRAME(title, body, FIRM+', all funds');

    /* ---------------- slides ---------------- */
    function sByFund(){
      const mx=Math.ceil(Math.max(...FUNDS.map(f=>f.fv))/20e6)*20e6, Y=v=>580-v/mx*400, gw=300, bw=100;
      let b='';
      for(let v=0; v<=mx; v+=20e6) b+=`<line x1="120" y1="${Y(v)}" x2="1216" y2="${Y(v)}" stroke="${LINE}"/>`+t(108,Y(v)+5,usd(v),{size:13,c:MUTE,a:'end'});
      FUNDS.forEach((f,i)=>{const x=200+i*(gw+60);
        b+=`<rect x="${x}" y="${Y(f.cost)}" width="${bw}" height="${580-Y(f.cost)}" fill="${GREY}"/>`+t(x+bw/2,Y(f.cost)-10,usd(f.cost),{size:15,w:600,a:'middle'});
        b+=`<rect x="${x+bw+12}" y="${Y(f.fv)}" width="${bw}" height="${580-Y(f.fv)}" fill="${ACC}"/>`+t(x+bw*1.5+12,Y(f.fv)-10,usd(f.fv),{size:15,w:600,a:'middle'});
        b+=t(x+bw+6,612,f.name,{size:16,w:600,a:'middle'})+t(x+bw+6,636,xx(f.fv/f.cost)+' on held cost',{size:14,c:MUTE,a:'middle'});});
      b+=`<rect x="1000" y="150" width="14" height="14" fill="${GREY}"/>`+t(1022,163,'Cost',{size:14,c:MUTE})+`<rect x="1080" y="150" width="14" height="14" fill="${ACC}"/>`+t(1102,163,'Fair value',{size:14,c:MUTE});
      return frame(usd(T.fv)+' of fair value on '+usd(T.cost)+' of cost across three funds', b);
    }
    function sSectors(){
      const secs=[...new Set(P.map(p=>p.s))].map(s=>({s,c:P.filter(p=>p.s===s).reduce((a,p)=>a+p.c,0),v:P.filter(p=>p.s===s).reduce((a,p)=>a+p.v,0)})).sort((a,b)=>b.v-a.v);
      const COL=['#2b59c3','#5a7cc9','#89a3dc','#b4c6ee','#d9622b','#e9a27e','#9aa3ad'];
      const bar=(y,lab,key,tot)=>{let x=230, s=t(64,y+36,lab,{size:18,w:600});
        secs.forEach((r,i)=>{const w=r[key]/tot*960; s+=`<rect x="${x}" y="${y}" width="${w}" height="56" fill="${COL[i]}"/>`; if(w>58) s+=t(x+w/2,y+35,pct0(r[key]/tot),{size:15,w:600,c:i<2||i===4?'#fff':INK,a:'middle'}); x+=w;}); return s;};
      let b=bar(170,'By cost','c',T.cost)+bar(290,'By value','v',T.fv);
      secs.forEach((r,i)=>{const x=64+(i%4)*290, y=420+Math.floor(i/4)*44; b+=`<rect x="${x}" y="${y}" width="16" height="16" fill="${COL[i]}"/>`+t(x+26,y+14,r.s+' · '+xx(r.v/r.c),{size:15});});
      const top=secs[0];
      return frame(top.s+' is the largest sector at '+pct0(top.v/T.fv)+' of value', b);
    }
    function sConc(){
      const rows=CO.slice().sort((a,b)=>b.v-a.v), top5=rows.slice(0,5), share=top5.reduce((a,r)=>a+r.v,0)/T.fv;
      const X=v=>300+v/25e6*640; let b='', cum=0;
      rows.slice(0,10).forEach((r,i)=>{const y=150+i*44; cum+=r.v; const inTop=i<5;
        b+=t(64,y+24,r.n+(r.funds.size>1?' ('+r.funds.size+' funds)':''),{size:16,w:inTop?600:400})+`<rect x="300" y="${y+6}" width="${X(r.v)-300}" height="26" fill="${inTop?ACC:GREY}"/>`+t(X(r.v)+10,y+25,usd(r.v)+' · '+pct0(r.v/T.fv),{size:15,w:600});});
      b+=`<rect x="1010" y="160" width="206" height="150" rx="8" fill="#f5f7fa"/>`+t(1030,196,'Top five',{size:16,c:MUTE})+t(1030,262,pct0(share),{size:54,w:600,c:ACC})+t(1030,292,'of portfolio value',{size:15,c:MUTE});
      b+=t(64,620,'Companies held by more than one fund are combined. Ten largest of '+CO.length+' companies shown.',{size:14,c:MUTE});
      return frame('Five companies hold '+pct0(share)+' of portfolio value', b);
    }
    function sAbove(){
      const g=[['Above cost',CO.filter(r=>r.v>r.c+1),ACC],['At cost',CO.filter(r=>Math.abs(r.v-r.c)<=1),GREY],['Below cost',CO.filter(r=>r.v<r.c-1),NEG]];
      let b='';
      g.forEach(([lab,rs,col],i)=>{const x=64+i*390, c=rs.reduce((a,r)=>a+r.c,0), v=rs.reduce((a,r)=>a+r.v,0);
        b+=`<rect x="${x}" y="150" width="360" height="460" rx="8" fill="#f5f7fa"/>`+`<rect x="${x}" y="150" width="360" height="8" fill="${col}"/>`;
        b+=t(x+24,206,lab,{size:20,w:600})+t(x+24,282,String(rs.length),{size:64,w:600,c:col})+t(x+24,312,rs.length===1?'company':'companies',{size:15,c:MUTE});
        b+=t(x+24,360,'Cost '+usd(c),{size:16})+t(x+24,388,'Value '+usd(v),{size:16})+t(x+24,416,(v>=c?'+':'')+usd(v-c)+' against cost',{size:16,w:600,c:col});
        rs.slice().sort((a,b)=>b.v/b.c-a.v/a.c).slice(0,5).forEach((r,j)=>{b+=t(x+24,462+j*28,r.n,{size:15,c:MUTE})+t(x+336,462+j*28,xx(r.v/r.c),{size:15,w:600,a:'end'});});
        if(rs.length>5) b+=t(x+24,462+5*28,'and '+(rs.length-5)+' more',{size:14,c:MUTE});});
      return frame(g[0][1].length+' of '+CO.length+' companies marked above cost, '+g[2][1].length+' below', b);
    }
    function sNew(){
      const rows=P.filter(p=>p.d>=YAGO && p.d<=ASOF).sort((a,b)=>a.d<b.d?-1:1), t0=dnum(YAGO), t1=dnum(ASOF), X=d=>120+(dnum(d)-t0)/(t1-t0)*1040;
      const firsts=new Set(); P.forEach(p=>{ if(!P.some(q=>q.n===p.n && q.d<p.d)) firsts.add(p.n+'|'+p.d); });
      // The window's start, the first day of each quarter inside it, and its end.
      const ticks=[YAGO]; for(let d=new Date(dnum(YAGO));;){d.setUTCMonth(Math.floor(d.getUTCMonth()/3)*3+3,1); const q=d.toISOString().slice(0,10); if(q>=ASOF) break; ticks.push(q);} ticks.push(ASOF);
      let b=`<line x1="120" y1="300" x2="1160" y2="300" stroke="${INK}" stroke-width="2"/>`;
      ticks.forEach(d=>{b+=`<line x1="${X(d)}" y1="292" x2="${X(d)}" y2="308" stroke="${INK}"/>`+t(X(d),334,dmon(d),{size:13,c:MUTE,a:'middle'});});
      rows.forEach((p,i)=>{const x=X(p.d), up=i%2===0, isNew=firsts.has(p.n+'|'+p.d), r=8+p.c/1e6*3;
        b+=`<circle cx="${x}" cy="300" r="${r}" fill="${isNew?ACC:'#fff'}" stroke="${ACC}" stroke-width="3"/>`;
        b+=`<line x1="${x}" y1="${up?300-r:300+r}" x2="${x}" y2="${up?205:395}" stroke="${GREY}"/>`;
        b+=t(x,up?180:420,p.n,{size:16,w:600,a:'middle'})+t(x,up?200:440,usd(p.c)+' · '+(isNew?'new':'follow-on')+' · '+p.f,{size:13,c:MUTE,a:'middle'});});
      const tot=rows.reduce((a,p)=>a+p.c,0), nNew=rows.filter(p=>firsts.has(p.n+'|'+p.d)).length;
      b+=`<rect x="64" y="500" width="1152" height="110" rx="8" fill="#f5f7fa"/>`+t(96,548,usd(tot)+' invested in the last twelve months',{size:22,w:600})+t(96,582,nNew+' new companies and '+(rows.length-nNew)+' follow-on '+(rows.length-nNew===1?'check':'checks')+'. Filled circles are new companies; circle size is check size.',{size:15,c:MUTE});
      return frame(rows.length+' checks and '+usd(tot)+' in the last twelve months', b);
    }
    function sScore(){
      const cols=[['Fund',64,'l'],['Vintage',330,'r'],['Committed',460,'r'],['Called',570,'r'],['Distributed',700,'r'],['NAV',810,'r'],['Net TVPI',915,'r'],['DPI',995,'r'],['Net IRR',1085,'r'],['Gross MOIC',1216,'r']];
      let b=''; cols.forEach(c=>{b+=t(c[1],170,c[0],{size:14,c:MUTE,w:600,a:c[2]==='l'?'start':'end'});}); b+=`<line x1="64" y1="186" x2="1216" y2="186" stroke="${INK}"/>`;
      FUNDS.forEach((f,i)=>{const y=236+i*70, v=[f.name,String(f.vintage),usd(f.commit),usd(f.called),usd(f.distributed),usd(f.nav),xx(f.tvpi),xx(f.dpi),f.netIrr==null?'n.m.':pct(f.netIrr),xx(f.gross)];
        if(i%2===0) b+=`<rect x="64" y="${y-38}" width="1152" height="62" fill="#f5f7fa"/>`;
        v.forEach((s,j)=>{b+=t(cols[j][1],y,s,{size:18,w:j===0||j===6?600:400,c:j===6?ACC:INK,a:cols[j][2]==='l'?'start':'end'});});});
      const sum=k=>FUNDS.reduce((a,f)=>a+f[k],0);
      b+=`<line x1="64" y1="430" x2="1216" y2="430" stroke="${INK}"/>`+t(64,466,'All funds',{size:18,w:600});
      [[460,sum('commit')],[570,sum('called')],[700,sum('distributed')],[810,sum('nav')]].forEach(([x,v])=>{b+=t(x,466,usd(v),{size:18,w:600,a:'end'});});
      b+=t(64,560,'Net figures are shown with gross MOIC. n.m.: IRR not meaningful for a fund in its first two years.',{size:14,c:MUTE});
      return frame('Three funds, '+usd(sum('commit'))+' committed, '+usd(sum('nav'))+' of NAV', b);
    }

    const secs = [...new Set(P.map(p=>p.s))];
    const shareSum = key => secs.reduce((a,sec)=>a+Math.round(P.filter(p=>p.s===sec).reduce((x,p)=>x+p[key],0)/T[key==='c'?'cost':'fv']*100),0);
    const windowCost = FUNDS.reduce((a,fd)=>a+P.filter(p=>p.f===fd.name&&p.d>=YAGO&&p.d<=ASOF).reduce((x,p)=>x+p.c,0),0);
    const OPTS=[
      {name:'Cost and value by fund',fn:sByFund,best:'Opening a firm update',scope:'All funds',effort:'Low',data:'Position cost and fair value',
        check:['Funds add up to the portfolio total',Math.abs(FUNDS.reduce((a,fd)=>a+fd.fv,0)-T.fv)<1&&Math.abs(FUNDS.reduce((a,fd)=>a+fd.cost,0)-T.cost)<1]},
      {name:'Sector mix',fn:sSectors,best:'Strategy and fundraising',scope:'All funds, held positions',effort:'Medium',data:'Position cost and value, company sector',
        check:['Sector shares add up to 100% by cost and by value',shareSum('c')===100&&shareSum('v')===100]},
      {name:'Concentration',fn:sConc,best:'Risk review, LP questions',scope:'All funds, by company',effort:'Low',data:'Position fair value'},
      {name:'Above and below cost',fn:sAbove,best:'Portfolio review',scope:'All funds, by company',effort:'Low',data:'Position cost and fair value'},
      {name:'New investments, last twelve months',fn:sNew,best:'Annual meeting',scope:'All funds',effort:'Medium',data:'Investment dates and check sizes',
        check:['Checks add up to the amount invested in the last twelve months',Math.abs(windowCost-P.filter(p=>p.d>=YAGO&&p.d<=ASOF).reduce((a,p)=>a+p.c,0))<1]},
      {name:'Fund scorecard',fn:sScore,best:'Appendix or reference page',scope:'Every fund in one table',effort:'Low',data:'Commitments, capital activity, NAV, performance',
        check:['Capital called and proceeds cover what each fund invested',FUNDS.every(fd=>fd.called+fd.proceeds-fd.distributed-(fd.cost+fd.realCost)-fd.cash+fd.liab>=0)]}];

    return PG_LEVEL('Firm level · '+FIRM+', all three funds', OPTS, {
      fundII: FUNDS[1],
      northwind: CO.find(r=>r.n===PG_COMPANY),
    });
  })(),
  fund: (() => {
    /* ---------------- illustrative data ---------------- */
    const F = {...PG_FUND_II, name:PG_FIRM.replace('Ventures',PG_FUND_II.name), ipStart:'2023-03-31', ipEnd:'2028-03-31', asOf:PG_AS_OF};
    const POS = PG_FUND_II_POSITIONS.map(([n,,,d,c,v])=>({n,d,c,v}));
    const EXIT = {d:'2023-04-12',c:F.realCost,proceeds:F.proceeds};
    const heldCost = POS.reduce((a,p)=>a+p.c,0), fv = POS.reduce((a,p)=>a+p.v,0);
    const nav = fv + F.cash - F.liab;
    const tvpi = (nav + F.distributed)/F.called, dpi = F.distributed/F.called;
    const grossMoic = (fv + EXIT.proceeds)/(heldCost + EXIT.c);
    const WALK = {open:85.3e6, contrib:4.5e6, distrib:0, unreal:2.0e6, fees:1.3e6};
    WALK.close = WALK.open + WALK.contrib - WALK.distrib + WALK.unreal - WALK.fees;
    // Day zero of the next quarter gives the last calendar day, even across year boundaries.
    const quarterEnd = offset=>{
      const d = new Date(dnum(F.asOf));
      d.setUTCMonth(3*(Math.floor(d.getUTCMonth()/3)+1+offset), 0);
      return d.toISOString().slice(0,10);
    };
    const previousEnd = quarterEnd(-1);
    const JT = [0.92,0.90,0.93,0.97,0.99,1.02,1.04,1.06,1.08,1.10,1.09,1.12,1.13,+tvpi.toFixed(3)];
    const JQ = JT.map((_,i)=>qlab(quarterEnd(i+1-JT.length)));
    const JI = [null,null,null,null,null,0.018,0.031,0.044,0.058,0.069,0.066,0.084,0.091,F.netIrr];
    const PEER = {tvpi:[0.95,1.05,1.20], irr:[-0.02,0.05,0.12], n:41};

    const frame = (title, body) => PG_FRAME(title, body, F.name);

    /* ---------------- slides ---------------- */
    function sGlance(){
      const tiles = [['Committed',usd(F.commit)],['Called',usd(F.called)],['Distributed',usd(F.distributed)],['NAV',usd(nav)],
                     ['Net TVPI',xx(tvpi)],['DPI',xx(dpi)],['Net IRR',pct(F.netIrr)],['Gross MOIC',xx(grossMoic)]];
      let b='';
      tiles.forEach((d,i)=>{const x=64+(i%4)*288, y=170+Math.floor(i/4)*220;
        b+=`<rect x="${x}" y="${y}" width="264" height="190" rx="8" fill="#f5f7fa"/>`+t(x+24,y+44,d[0],{size:17,c:MUTE})+t(x+24,y+118,d[1],{size:d[1].length>9?36:46,w:600,c:i===4?ACC:INK});});
      b+=t(64,640,'Net TVPI and net IRR shown with gross MOIC, as required for performance shown to investors.',{size:15,c:MUTE});
      return frame('Fund II: '+xx(tvpi)+' net TVPI, '+Math.round(100*F.called/F.commit)+'% called', b);
    }
    function sWalk(){
      const steps=[['NAV '+dfull(previousEnd).slice(0,-5),WALK.open,'t'],['Contributions',WALK.contrib,'s'],['Distributions',-WALK.distrib,'s'],['Unrealized gain',WALK.unreal,'s'],['Fees and expenses',-WALK.fees,'s'],['NAV '+dfull(F.asOf).slice(0,-5),WALK.close,'t']];
      const lo=80e6, hi=Math.ceil((WALK.close+1e6)/5e6)*5e6, Y=v=>590-(v-lo)/(hi-lo)*420, bw=130, gap=(1152-6*bw)/5;
      let b='', run=0;
      for(let v=lo; v<=hi; v+=5e6){ b+=`<line x1="64" y1="${Y(v)}" x2="1216" y2="${Y(v)}" stroke="${LINE}"/>`; }
      b+=t(64,150,'Axis starts at '+usd(lo),{size:13,c:MUTE});
      steps.forEach((s,i)=>{const x=64+i*(bw+gap); let y0,y1,col;
        if(s[2]==='t'){run=s[1]; y0=Y(run); y1=Y(lo); col=INK;} else {const a=run, z=run+s[1]; y0=Y(Math.max(a,z)); y1=Y(Math.min(a,z)); col=s[1]<0?NEG:ACC; run=z;}
        b+=`<rect x="${x}" y="${y0}" width="${bw}" height="${Math.max(2,y1-y0)}" fill="${col}"/>`;
        b+=t(x+bw/2,y0-12,s[2]==='t'?usd(s[1]):(s[1]===0?'$0':(s[1]>0?'+':'')+usd(s[1])),{size:17,w:600,a:'middle'});
        b+=t(x+bw/2,622,s[0],{size:15,c:MUTE,a:'middle'});});
      return frame('NAV grew '+usd(WALK.close-WALK.open)+' in '+qlab(F.asOf).split(' ')[0]+', mostly new capital', b);
    }
    function sJcurve(){
      const X=i=>110+i*(1080/(JQ.length-1)), Y=v=>560-(v-0.85)/(1.25-0.85)*380, Yi=v=>560-(v+0.02)/(0.32)*380;
      let b='';
      [0.9,1.0,1.1,1.2].forEach(v=>{b+=`<line x1="110" y1="${Y(v)}" x2="1190" y2="${Y(v)}" stroke="${v===1?'#b9c1ca':LINE}" ${v===1?'stroke-dasharray="6 5"':''}/>`+t(98,Y(v)+5,v.toFixed(1)+'x',{size:13,c:MUTE,a:'end'});});
      [0,0.1,0.2,0.3].forEach(v=>{b+=t(1202,Yi(v)+5,Math.round(v*100)+'%',{size:13,c:'#5a7cc9'});});
      b+=`<polyline fill="none" stroke="${ACC}" stroke-width="4" points="${JT.map((v,i)=>X(i)+','+Y(v)).join(' ')}"/>`;
      const ip=JI.map((v,i)=>v==null?null:X(i)+','+Yi(v)).filter(Boolean).join(' ');
      b+=`<polyline fill="none" stroke="${ACC2}" stroke-width="3" stroke-dasharray="8 6" points="${ip}"/>`;
      JQ.forEach((q,i)=>{ if(i%2===1||i===JQ.length-1) b+=t(X(i),596,q,{size:13,c:MUTE,a:'middle'}); });
      b+=t(X(JQ.length-1)-8,Y(JT[JT.length-1])-16,'Net TVPI '+xx(tvpi),{size:16,w:600,c:ACC,a:'end'});
      b+=t(X(JQ.length-1)-8,Yi(F.netIrr)+34,'Net IRR '+pct(F.netIrr),{size:16,w:600,c:'#5a7cc9',a:'end'});
      b+=t(110,150,'Solid: net TVPI (left axis) · dashed: net IRR (right axis), from the first meaningful quarter',{size:13,c:MUTE});
      const since = JT.reduce((start,v,i)=>v<=1 ? i+1 : start,0);
      const date = quarterEnd(since+1-JT.length);
      return frame(since<JT.length ? 'Above 1.0x net since '+qlab(date).split(' ')[0]+' '+date.slice(0,4) : 'Net TVPI and IRR by quarter', b);
    }
    function sDeploy(){
      const t0=dnum(F.ipStart), t1=dnum(F.ipEnd), now=dnum(F.asOf), X=d=>110+(d-t0)/(t1-t0)*1080, Y=v=>580-v/160e6*420;
      const ev=[EXIT].concat(POS).map(p=>({d:dnum(p.d),c:p.c})).sort((a,b)=>a.d-b.d);
      let cum=0, pts=[X(t0)+','+Y(0)];
      ev.forEach(e=>{pts.push(X(e.d)+','+Y(cum)); cum+=e.c; pts.push(X(e.d)+','+Y(cum));}); pts.push(X(now)+','+Y(cum));
      let b='';
      [0,50e6,100e6,150e6].forEach(v=>{b+=`<line x1="110" y1="${Y(v)}" x2="1190" y2="${Y(v)}" stroke="${LINE}"/>`+t(98,Y(v)+5,usd(v),{size:13,c:MUTE,a:'end'});});
      b+=`<line x1="110" y1="${Y(F.commit)}" x2="1190" y2="${Y(F.commit)}" stroke="${INK}" stroke-width="2"/>`+t(1190,Y(F.commit)-10,'Commitments '+usd(F.commit),{size:14,c:MUTE,a:'end'});
      b+=`<polygon fill="${ACC}" fill-opacity=".14" points="${pts.join(' ')} ${X(now)},${Y(0)}"/><polyline fill="none" stroke="${ACC}" stroke-width="4" points="${pts.join(' ')}"/>`;
      b+=`<line x1="${X(now)}" y1="160" x2="${X(now)}" y2="580" stroke="${NEG}" stroke-width="2"/>`+t(X(now)+10,176,'Today',{size:14,c:NEG,w:600});
      b+=t(X(now)+10,Y(cum)-10,'Invested '+usd(cum),{size:16,w:600,c:ACC});
      for(let y=2024;y<=2028;y++) b+=t(X(Date.UTC(y,0,1)),606,String(y),{size:13,c:MUTE,a:'middle'});
      const share=cum/F.commit, el=(now-t0)/(t1-t0);
      return frame(Math.round(share*100)+'% invested with '+Math.round(el*100)+'% of the investment period gone', b);
    }
    function sMoic(){
      const rows=POS.map(p=>({n:p.n,m:p.v/p.c})).sort((a,b)=>b.m-a.m), X=m=>300+m/2*820;
      let b=`<line x1="${X(1)}" y1="140" x2="${X(1)}" y2="${150+rows.length*44}" stroke="#b9c1ca" stroke-dasharray="6 5"/>`+t(X(1),134,'1.0x',{size:13,c:MUTE,a:'middle'});
      rows.forEach((r,i)=>{const y=150+i*44; b+=t(64,y+24,r.n,{size:16})+`<rect x="300" y="${y+6}" width="${X(r.m)-300}" height="26" fill="${r.m<1?NEG:(r.m===1?'#b9c1ca':ACC)}"/>`+t(X(r.m)+10,y+25,xx(r.m),{size:15,w:600});});
      const up=rows.filter(r=>r.m>1).length, dn=rows.filter(r=>r.m<1).length;
      return frame(up+' of '+rows.length+' held positions marked above cost, '+dn+' below', b);
    }
    function sPeer(){
      const row=(y,lab,q,v,fmt,lo,hi)=>{const X=x=>330+(x-lo)/(hi-lo)*820; let s=t(64,y+8,lab,{size:18,w:600});
        s+=`<line x1="330" y1="${y}" x2="1150" y2="${y}" stroke="${LINE}" stroke-width="10" stroke-linecap="round"/>`;
        s+=`<line x1="${X(q[0])}" y1="${y}" x2="${X(q[2])}" y2="${y}" stroke="#c7d3ee" stroke-width="22"/>`;
        s+=`<line x1="${X(q[1])}" y1="${y-16}" x2="${X(q[1])}" y2="${y+16}" stroke="${MUTE}" stroke-width="3"/>`;
        s+=t(X(q[0]),y+44,'25th '+fmt(q[0]),{size:13,c:MUTE,a:'middle'})+t(X(q[1]),y-26,'Median '+fmt(q[1]),{size:13,c:MUTE,a:'middle'})+t(X(q[2]),y+44,'75th '+fmt(q[2]),{size:13,c:MUTE,a:'middle'});
        s+=`<circle cx="${X(v)}" cy="${y}" r="13" fill="${ACC}"/>`+t(X(v),y-26,'Fund II '+fmt(v),{size:16,w:600,c:ACC,a:'middle'}); return s;};
      let b=row(270,'Net TVPI',PEER.tvpi,tvpi,xx,0.85,1.35)+row(450,'Net IRR',PEER.irr,F.netIrr,pct,-0.06,0.18);
      b+=t(64,600,'Peers: '+PEER.n+' funds of the '+F.vintage+' vintage in Carta benchmarks, as of '+dfull(previousEnd)+'.',{size:14,c:MUTE});
      return frame('Above the peer median on both net measures', b);
    }

    const OPTS=[
      {name:'Fund at a glance',fn:sGlance,best:'Opening the fund section',scope:'One fund',effort:'Low',data:'Commitments, capital activity, NAV, performance',
        check:['NAV matches the NAV walk\'s closing NAV',Math.abs(nav-WALK.close)<1]},
      {name:'Quarter NAV walk',fn:sWalk,best:'Quarterly LP updates',scope:'One fund, one quarter',effort:'Medium',data:'Monthly NAV, contributions, gains, fees'},
      {name:'J-curve',fn:sJcurve,best:'Annual meeting, young funds',scope:'One fund, since inception',effort:'Medium',data:'Quarterly performance history'},
      {name:'Deployment clock',fn:sDeploy,best:'Showing investment pace',scope:'One fund',effort:'Low',data:'Investment dates and cost, fund terms'},
      {name:'Positions by MOIC',fn:sMoic,best:'Portfolio review',scope:'Held positions in one fund',effort:'Low',data:'Position cost and fair value'},
      {name:'Peer benchmark',fn:sPeer,best:'Fundraising and annual meeting',scope:'One fund against its vintage',effort:'Medium',data:'Fund performance, Carta benchmarks',
        check:['Peer quartiles are in order',[PEER.tvpi,PEER.irr].every(q=>q[0]<q[1]&&q[1]<q[2])]}];

    return PG_LEVEL('Fund level · '+F.name, OPTS, {
      fundII: {...F, nav, tvpi, dpi, gross:grossMoic},
      northwind: POS.find(p=>p.n===PG_COMPANY),
    });
  })(),
  company: (() => {
    /* ---------------- illustrative data ---------------- */
    const FIRM = PG_FIRM, CO = PG_COMPANY;
    // Reconcile the company’s check and mark history independently against portfolio balances.
    /* every check: date, fund, security, amount */
    const CHECKS = [
      {d:'2023-05-15', f:'Fund II', sec:'Series A Preferred', amt:9.0e6, note:'Led the round'},
      {d:'2025-09-18', f:'Opportunity Fund I', sec:'Series B Preferred', amt:5.0e6, note:'Pro rata in the Series B'}];
    /* quarter-end marks by fund (fair value); cost steps up on each check */
    const Q = ['2023-06-30','2023-09-30','2023-12-31','2024-03-31','2024-06-30','2024-09-30','2024-12-31','2025-03-31','2025-06-30','2025-09-30','2025-12-31','2026-03-31','2026-06-30','2026-09-30'];
    const MK = {
      'Fund II':           [9.0,9.0,9.0,9.0,9.9,9.9,10.8,10.8,11.7,13.5,13.5,14.4,15.3,16.2].map(v=>v*1e6),
      'Opportunity Fund I':[null,null,null,null,null,null,null,null,null,5.0,5.0,5.333,5.667,6.0].map(v=>v==null?null:Math.round(v*1e6))};
    const VEH = Object.keys(MK).map(f=>{const c=CHECKS.filter(k=>k.f===f).reduce((a,k)=>a+k.amt,0), m=MK[f]; return {f, first:CHECKS.find(k=>k.f===f).d, c, v:m[m.length-1]};});
    const TOT = {c:VEH.reduce((a,v)=>a+v.c,0), v:VEH.reduce((a,v)=>a+v.v,0)};
    /* company-reported metrics, at entry and latest (Carta data collection) */
    const MET = [['ARR','$6.0M','$21.5M',true],['Revenue growth, yearly','92%','48%',false],['Gross margin','68%','76%',true],['Net revenue retention','115%','128%',true],['Headcount','42','118',true]];
    const ASOF = PG_AS_OF;

    const frame = (title, body) => PG_FRAME(title, body, FIRM+', '+CO+', all funds');

    /* ---------------- slides ---------------- */
    function sMarks(){
      const cost=Q.map(q=>CHECKS.filter(k=>k.d<=q).reduce((a,k)=>a+k.amt,0)), val=Q.map((q,i)=>Object.values(MK).reduce((a,m)=>a+(m[i]||0),0));
      const X=i=>120+i*(1060/(Q.length-1)), mx=25e6, Y=v=>570-v/mx*400;
      let b='';
      for(let v=0; v<=mx; v+=5e6) b+=`<line x1="120" y1="${Y(v)}" x2="1180" y2="${Y(v)}" stroke="${LINE}"/>`+t(108,Y(v)+5,usd(v),{size:13,c:MUTE,a:'end'});
      let cs=''; cost.forEach((c,i)=>{ cs+=(i?` ${X(i)},${Y(cost[i-1])}`:'')+` ${X(i)},${Y(c)}`; });
      b+=`<polyline fill="none" stroke="${INK}" stroke-width="2.5" stroke-dasharray="7 6" points="${cs.trim()}"/>`;
      b+=`<polygon fill="${ACC}" fill-opacity=".12" points="${val.map((v,i)=>X(i)+','+Y(v)).join(' ')} ${X(Q.length-1)},${Y(0)} ${X(0)},${Y(0)}"/>`;
      b+=`<polyline fill="none" stroke="${ACC}" stroke-width="4" points="${val.map((v,i)=>X(i)+','+Y(v)).join(' ')}"/>`;
      val.forEach((v,i)=>{b+=`<circle cx="${X(i)}" cy="${Y(v)}" r="5" fill="${ACC}"/>`;});
      Q.forEach((q,i)=>{ if(i%2===1||i===Q.length-1) b+=t(X(i),600,qlab(q),{size:13,c:MUTE,a:'middle'}); });
      const L=Q.length-1;
      b+=t(X(L)-6,Y(val[L])-16,usd(val[L])+' value',{size:16,w:600,c:ACC,a:'end'})+t(X(L)-6,Y(cost[L])+28,usd(cost[L])+' cost',{size:16,w:600,a:'end'});
      const iB=Q.indexOf('2025-09-30'); b+=`<line x1="${X(iB)}" y1="150" x2="${X(iB)}" y2="570" stroke="${GREY}"/>`+t(X(iB)+8,166,'Series B, Sep 2025',{size:14,c:MUTE});
      b+=t(120,150,'Line: fair value · dashed: cost · quarter ends, all funds combined',{size:13,c:MUTE});
      return frame(xx(TOT.v/TOT.c)+' on '+usd(TOT.c)+' of cost across two funds', b);
    }
    function sChecks(){
      const t0=dnum('2023-01-01'), t1=dnum('2026-12-31'), X=d=>120+(dnum(d)-t0)/(t1-t0)*1040;
      let b=`<line x1="120" y1="320" x2="1160" y2="320" stroke="${INK}" stroke-width="2"/>`;
      for(let y=2023;y<=2026;y++){ const x=X(y+'-01-01'); b+=`<line x1="${x}" y1="312" x2="${x}" y2="328" stroke="${INK}"/>`+t(x,354,String(y),{size:14,c:MUTE,a:'middle'}); }
      b+=`<line x1="${X(ASOF)}" y1="290" x2="${X(ASOF)}" y2="350" stroke="${NEG}" stroke-width="2"/>`+t(X(ASOF),380,'Today',{size:14,w:600,c:NEG,a:'middle'});
      CHECKS.forEach((k,i)=>{const x=X(k.d), r=10+k.amt/1e6*2.4;
        b+=`<circle cx="${x}" cy="320" r="${r}" fill="${ACC}"/>`+`<line x1="${x}" y1="${320-r}" x2="${x}" y2="226" stroke="${GREY}"/>`;
        b+=t(x,170,usd(k.amt)+' · '+k.sec,{size:18,w:600,a:'middle'})+t(x,196,dmon(k.d)+' · '+k.f+' · '+k.note,{size:14,c:MUTE,a:'middle'});});
      b+=`<rect x="64" y="450" width="1152" height="150" rx="8" fill="#f5f7fa"/>`;
      [['Checks',String(CHECKS.length)],['Total invested',usd(TOT.c)],['First check',dmon(CHECKS[0].d)],['Latest check',dmon(CHECKS[CHECKS.length-1].d)]].forEach((f,i)=>{const x=96+i*282; b+=t(x,500,f[0],{size:15,c:MUTE})+t(x,556,f[1],{size:36,w:600});});
      return frame(CHECKS.length+' checks, '+usd(TOT.c)+' invested since '+dmon(CHECKS[0].d), b);
    }
    function sCostVal(){
      const W=v=>v/22e6*600; let b='';
      const bars=[['Fund II',VEH[0]],['Opportunity Fund I',VEH[1]],['All funds',{c:TOT.c,v:TOT.v}]];
      bars.forEach(([lab,r],i)=>{const y=170+i*140, all=i===2;
        b+=t(64,y+26,lab,{size:18,w:600})+t(64,y+52,xx(r.v/r.c),{size:16,c:all?ACC:MUTE,w:all?600:400});
        b+=`<rect x="300" y="${y}" width="${W(r.c)}" height="34" fill="${GREY}"/>`+t(300+W(r.c)+10,y+24,'Cost '+usd(r.c),{size:15});
        b+=`<rect x="300" y="${y+44}" width="${W(r.v)}" height="34" fill="${ACC}"/>`+t(300+W(r.v)+10,y+68,'Value '+usd(r.v)+' · +'+usd(r.v-r.c),{size:15,w:600});});
      return frame('Worth '+usd(TOT.v)+' today, '+usd(TOT.v-TOT.c)+' above cost', b);
    }
    function sVehicles(){
      const cols=[['Fund',64,'l'],['First check',520,'l'],['Cost',780,'r'],['Value',920,'r'],['MOIC',1040,'r'],['Share of cost',1216,'r']];
      let b=''; cols.forEach(c=>{b+=t(c[1],180,c[0],{size:14,c:MUTE,w:600,a:c[2]==='l'?'start':'end'});}); b+=`<line x1="64" y1="196" x2="1216" y2="196" stroke="${INK}"/>`;
      VEH.forEach((r,i)=>{const y=250+i*70, v=[r.f,dmon(r.first),usd(r.c),usd(r.v),xx(r.v/r.c),pct0(r.c/TOT.c)];
        if(i%2===0) b+=`<rect x="64" y="${y-38}" width="1152" height="62" fill="#f5f7fa"/>`;
        v.forEach((s,j)=>{b+=t(cols[j][1],y,s,{size:19,w:j===0?600:400,a:cols[j][2]==='l'?'start':'end'});});});
      b+=`<line x1="64" y1="374" x2="1216" y2="374" stroke="${INK}"/>`;
      [['All funds',64,'l'],[usd(TOT.c),780,'r'],[usd(TOT.v),920,'r'],[xx(TOT.v/TOT.c),1040,'r'],['100%',1216,'r']].forEach(([s,x,a])=>{b+=t(x,412,s,{size:19,w:600,c:x===1040?ACC:INK,a:a==='l'?'start':'end'});});
      b+=t(64,500,'The two funds hold different securities at different prices, so their MOICs differ: Fund II bought the Series A,',{size:16,c:MUTE});
      b+=t(64,526,'Opportunity Fund I the Series B at a higher price.',{size:16,c:MUTE});
      return frame('Held by two funds: Fund II has '+pct0(VEH[0].c/TOT.c)+' of the cost', b);
    }
    const [arr, growth, margin] = MET;
    const range = row=>row[1]+' to '+row[2];
    function sMetrics(){
      let b=t(64,170,'Metric',{size:14,c:MUTE,w:600})+t(640,170,'At entry, '+dmon(CHECKS[0].d),{size:14,c:MUTE,w:600,a:'end'})+t(900,170,'Latest, '+dmon(ASOF),{size:14,c:MUTE,w:600,a:'end'})+`<line x1="64" y1="186" x2="1216" y2="186" stroke="${INK}"/>`;
      MET.forEach((m,i)=>{const y=236+i*66;
        if(i%2===0) b+=`<rect x="64" y="${y-38}" width="1152" height="60" fill="#f5f7fa"/>`;
        b+=t(64,y,m[0],{size:19,w:600})+t(640,y,m[1],{size:22,c:MUTE,a:'end'})+t(900,y,m[2],{size:24,w:600,c:m[3]?ACC:NEG,a:'end'});
        b+=t(940,y,m[3]?'Improved':'Slower, at larger scale',{size:15,c:m[3]?ACC:NEG});});
      b+=t(64,600,'Company-reported figures collected through Carta. Annual growth went from '+range(growth)+' as ARR went from '+range(arr)+'.',{size:15,c:MUTE});
      return frame('ARR changed from '+range(arr)+' since our first check', b);
    }
    function sSummary(){
      const lines=[
        'We first invested in '+CO+' in '+dmon(CHECKS[0].d)+', leading its Series A with '+usd(CHECKS[0].amt)+' from Fund II.',
        'Opportunity Fund I added '+usd(CHECKS[1].amt)+' in the Series B in '+dmon(CHECKS[1].d)+'.',
        'Across both funds we have invested '+usd(TOT.c)+'. At '+dfull(PG_AS_OF)+' the position is worth '+usd(TOT.v)+', '+xx(TOT.v/TOT.c)+' on cost.',
        'Since our first check, ARR changed from '+range(arr)+' and gross margin from '+range(margin)+'.',
        'Annual revenue growth changed from '+range(growth)+'.'];
      let b='', y=196; lines.forEach(l=>{b+=t(64,y,l,{size:24}); y+=58;});
      b+=`<rect x="64" y="500" width="1152" height="100" rx="8" fill="#f5f7fa"/>`;
      [['Invested',usd(TOT.c)],['Value',usd(TOT.v)],['Gross MOIC',xx(TOT.v/TOT.c)],['Funds',String(VEH.length)]].forEach((f,i)=>{const x=96+i*282; b+=t(x,536,f[0],{size:15,c:MUTE})+t(x,578,f[1],{size:28,w:600,c:i===2?ACC:INK});});
      return frame(CO+' in one paragraph', b);
    }

    const lastValue = Object.values(MK).reduce((a,m)=>a+(m[m.length-1]||0),0);
    const OPTS=[
      {name:'Mark history',fn:sMarks,best:'Case study, annual meeting',scope:'One company, all funds',effort:'Low',data:'Quarter-end marks, check dates'},
      {name:'Check timeline',fn:sChecks,best:'Case study opener',scope:'One company, all funds',effort:'Low',data:'Investment dates, amounts, securities',
        check:['Checks add up to the total cost',Math.abs(CHECKS.reduce((a,k)=>a+k.amt,0)-TOT.c)<1]},
      {name:'Cost against value today',fn:sCostVal,best:'Portfolio review',scope:'One company, by fund',effort:'Low',data:'Position cost and fair value'},
      {name:'Position across vehicles',fn:sVehicles,best:'Companies held by several funds',scope:'One company, every fund that holds it',effort:'Medium',data:'Positions by fund, first check dates',
        check:['Shares of cost add up to 100%',VEH.reduce((a,v)=>a+Math.round(v.c/TOT.c*100),0)===100]},
      {name:'Key metrics, entry against now',fn:sMetrics,best:'Case study, board prep',scope:'One company',effort:'Medium',data:'Company metrics from Carta data collection',reported:true,
        check:['Every metric has an entry and a latest figure',MET.every(m=>m[1]&&m[2])]},
      {name:'One-paragraph summary',fn:sSummary,best:'Appendix or speaker notes',scope:'One company',effort:'Low',data:'Checks, marks, company metrics'}];

    return PG_LEVEL('Company level · '+CO+', held by two funds', OPTS, {
      value: TOT.v,
      cost: TOT.c,
      fundII: VEH[0],
    });
  })(),
  };
})();

// What the levels share, compared once the three are built: [holds, label].
const PG_SLIDES_TIE = (() => {
  const { firm, fund, company } = PG_SLIDE_LEVELS;
  const same = (a, b) => Math.abs(a - b) < 1;
  const scorecard = firm.figures.fundII, glance = fund.figures.fundII;
  const fields = ['commit','called','distributed','nav','tvpi','dpi','netIrr','gross'];
  return [
    [fields.every(key=>scorecard[key]===glance[key]), 'Fund II figures match in the scorecard and fund overview'],
    [same(firm.figures.northwind.c, company.figures.cost) && same(firm.figures.northwind.v, company.figures.value), 'Northwind Labs cost and value match in the firm and company slides'],
    [same(fund.figures.northwind.c, company.figures.fundII.c) && same(fund.figures.northwind.v, company.figures.fundII.v), 'Fund II\'s Northwind Labs position matches in the fund and company slides'],
  ];
})();
