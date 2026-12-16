import asyncio, sys, json, random
sys.path.insert(0,'.')
from harness import Sim
FAST = "(() => { const o = window.setTimeout.bind(window); window.setTimeout = (f, t, ...a) => o(f, Math.min(t || 0, 4), ...a); window.__dur = 3; })()"
DAY = r"""
async (accs) => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const log = { lec:null, boards:{}, screens:[], errs:[] };
  const rnd = () => Math.random();
  for (const k of (window.__order || ['kor','math','eng','rev'])) {
    if (boardState(k) === 'done') continue;
    try { ACT.board({ dataset:{ k } }); } catch (e) { log.errs.push(k + ' board 오류 ' + e.message + ' ' + JSON.stringify(day().boards[k] && day().boards[k].cur) + ' ' + JSON.stringify(curr(k === 'rev' ? 'math' : k))); go('home'); continue; } await sleep(5);
    if (SCREEN !== 'intro') { log.errs.push(k + ': intro 아님 ' + SCREEN); continue; }
    const b = RUN.b; log.boards[k] = { n:b.qs.length, wait:!!b.waitLec, lec:b.cur && b.cur.lec || null, test:b.cur && b.cur.test, lesson:b.cur && b.cur.lesson };
    ACT.begin();
    await sleep(5);
    const ov = document.querySelector('.eye-overlay');
    if (ov) {
      if (!ov.querySelector('[data-lecgo]')) log.errs.push(k + ': 강의 안내에 버튼 없음');
      if (!/팔 길이/.test(ov.textContent)) log.errs.push(k + ': 거리 안내 없음');
      const xn = xlecDue(b) ? b.xlec : null;   // 12/16 오늘의 영상(보충)은 골라 보기처럼 (몇 강 봤는지 안 물음)
      ov.remove(); LECW = { s:b.cur.subj, n:xn || b.cur.lec, at:Date.now() - 28 * 60000, opt:!!xn, k:RUN.k }; go('lecwait'); await sleep(3);
      if (SCREEN !== 'lecwait') log.errs.push('lecwait 아님');
      ACT.lecdone({ dataset:{ sure:'1' } }); await sleep(3);
      if (SCREEN === 'leccheck') { ACT.lecwatched({ dataset:{ v:String(b.cur.lec) } }); await sleep(3); }
      if (SCREEN !== 'eyebreak') log.errs.push('강의 뒤 눈쉬기 아님 ' + SCREEN);
      log.lec = { s:b.cur.subj, n:xn || b.cur.lec, x:!!xn };
      ACT.eyedone({ dataset:{ v:document.querySelector('#eyedone').dataset.v } }); await sleep(3);
      if (xn) { if (!b.xlecDone) log.errs.push(k + ': 오늘의 영상 다 봤는데 xlecDone 아님'); if (SCREEN === 'intro') { ACT.begin(); await sleep(5); } }
    }
    if (SCREEN === 'cards') { const l = lessonById(CARDS.lesson); CARDS.i = l.cards.length - 1; ACT.cardsdone(); await sleep(3); }
    let guard = 0;
    while (SCREEN === 'q' && guard++ < 60) {
      const q = RUN.q, r = rnd(); const acc = accs[k] || .78;
      const right = q.input === 'numpad' ? Number(q.ans) : q.ans;
      const wrong = q.input === 'numpad' ? Number(q.ans) + 1 : q.input === 'choice' ? q.opts.find(o => String(o) !== String(q.ans)) : 'zzzz'.slice(0, q.ans.length);
      if (r < acc) { answer(right); }
      else if (r < acc + (1 - acc) / 2) { answer(wrong); await sleep(2); answer(right); }
      else { answer(wrong); await sleep(2); answer(wrong); await sleep(2); nextQ(); }
      await sleep(8);
    }
    if (SCREEN === 'write') { log.write = (log.write || 0) + 1; if (rnd() < .5) ACT.writeskip(); else { saveWrite('data:image/jpeg;base64,AAAA'); afterWrite(); } await sleep(5); }
    if (SCREEN === 'dict') { const dt = day().dict; dt.idx = 10; ACT.skipphoto(); await sleep(5); }
    if (SCREEN !== 'reward') log.errs.push(k + ': 보상 화면 아님 ' + SCREEN);
    const res = day().boards[k].cur && day().boards[k].cur.result;
    log.boards[k].res = res ? (res.test ? 'T' : '') + (res.pass ? 'pass' : 'fail') + Math.round(res.rate * 100) : null;
    log.boards[k].correct = day().boards[k].correct;
    go('home'); await sleep(3);
  }
  log.done = day().done;
  log.prog = Object.fromEntries(['math','kor','eng'].map(s => [s, currLabel(s)]));
  log.mins = Object.values(day().boards).reduce((a, b) => a + (b.n || 0), 0);
  return log;
}
"""

async def main():
    days = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    async with Sim('R_재도전') as s:
        await s.click('[data-a="start"]')
        await s.ev(FAST)
        out = []
        for d in range(days):
            log = await s.p.evaluate(f"({DAY})({{eng:.6, kor:.8, math:.76, rev:.78}})")
            if log['errs']: s.issues.append((d, log['errs']))
            out.append(f"D{d+1:02d} " + ' '.join(f"{k}:{b['n']}{'['+b['res']+']' if b.get('res') else ''}" for k, b in log['boards'].items()) + f" | {log['prog']['eng']}")
            await s.ev("(S.dayOffset = (S.dayOffset || 0) + 1, RUN = null, save())")
        print(*out, sep='\n')
        st = await s.ev("({e:curr('eng'), m:curr('math'), k:curr('kor')})")
        for nm in 'emk':
            t = st[nm]['tests']; print(nm, '평가', len(t), '통과', sum(1 for x in t if x['pass']), [ (x['unit'], x['rate'], x['pass']) for x in t])
            tries = [v['tries'] for v in st[nm]['done'].values()]; print(nm, '차시 시도 최대', max(tries or [0]), '평균', round(sum(tries)/max(1,len(tries)),2))
if __name__ == '__main__': asyncio.run(main())
