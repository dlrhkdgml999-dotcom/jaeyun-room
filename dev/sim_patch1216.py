"""12/16 실제 기록 패치 검증
A 영어 낱말 만들기: 블록 5개, 처음 틀리면 첫 글자 채움 → 기다리면 다음 글자 반짝 → 따라 눌러 맞힘(두 번째 정답으로 기록)
B 그림 힌트: 수학 10 만들기 덧셈·뺄셈(10칸 상자), 국어 차례 말(① 먼저 → ② 그다음에 → ③ 마지막으로)
C 복습 판: 같은 모양 2개까지, 영어 절반까지 (밀린 영어 낱말 만들기 20개여도)
D 태블릿 가로·폰 캡처 (힌트가 화면 안에)"""
import asyncio, sys
sys.path.insert(0, '.')
from harness import Sim

PUT_Q = r"""
async (src) => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const q = (0, eval)('(' + src + ')')();
  if (!RUN || !RUN.b) { const k = q.subj === 'rev' ? 'rev' : q.subj; ACT.board({ dataset:{ k } }); await sleep(20); }
  RUN.b.qs.splice(RUN.b.idx, 0, q); RUN.b.cardsSeen = true; RUN.b.xlecDone = true; go('q'); await sleep(30);
  return { key:q.key, ans:q.ans, tiles:q.tiles, type:q.type, prompt:q.prompt, input:q.input };
}
"""

async def main():
    async with Sim('P1216') as s:
        await s.click('[data-a="start"]')
        await s.ev("window.__noListenWait = true; window.__glowWait = 60")
        # A
        q = await s.p.evaluate(PUT_Q, "() => { for (let i = 0; i < 400; i++) { const q = lessonQ(lessonById('e4-2')); if (q.input === 'build') return q; } }")
        print('A 문제', q)
        s.expect(q['input'] == 'build' and len(q['tiles']) == 5, f"A: 블록 5개 아님 {q['tiles']}")
        ans = q['ans']
        wrong = await s.ev("(() => { const q = RUN.q; const bad = q.tiles.filter(t => !q.ans.includes(t)); return bad.slice(0, q.ans.length).concat(q.ans.split('')).slice(0, q.ans.length); })()")
        for ch in wrong:
            await s.ev(f"(() => {{ const i = RUN.q.tiles.findIndex((t, j) => t === {ch!r} && !RUN.built.includes(j)); ACT.tile({{ dataset:{{ i:String(i) }} }}); }})()")
        await s.p.wait_for_timeout(500)
        st = await s.ev("({ tries:RUN.tries, built:RUN.built.map(i => RUN.q.tiles[i]).join(''), guide:RUN.guide, glow:[...document.querySelectorAll('.tiles button.glow')].map(b => b.textContent) })")
        print('A 첫 오답 뒤', st)
        s.expect(st['tries'] == 1 and st['guide'] and st['built'] == ans[0], f'A: 첫 글자 안 채움 {st}')
        s.expect(st['glow'] == [ans[1]], f"A: 다음 글자({ans[1]}) 반짝 아님 {st['glow']}")
        await s.shot('A_tab_glow')
        for ch in ans[1:]:
            await s.ev(f"(() => {{ const i = RUN.q.tiles.findIndex((t, j) => t === {ch!r} && !RUN.built.includes(j)); ACT.tile({{ dataset:{{ i:String(i) }} }}); }})()")
            await s.p.wait_for_timeout(150)
        await s.p.wait_for_timeout(500)
        lg = await s.ev("(() => { const l = RUN.b.log || []; return l[l.length - 1]; })()")
        print('A 기록', lg)
        s.expect(lg and lg[1] == ans and lg[3] == 2, f'A: 따라 해서 맞힌 게 두 번째 정답으로 안 남음 {lg}')
        await s.ev("(() => { clearTimeout(RUN.glowT); go('home'); RUN = null; })()")

        # B
        for gen, want in [
            ("() => { for (let i = 0; i < 500; i++) { const q = lessonQ(lessonById('m4-2')); if (/^make10/.test(q.type)) return q; } }", 'frames'),
            ("() => { for (let l of ['m4-3','m4-4','m4-5']) for (let i = 0; i < 500; i++) { const q = lessonQ(lessonById(l)); if (/^sub10/.test(q.type)) return q; } }", 'frames'),
            ("() => { for (let i = 0; i < 300; i++) { const q = lessonQ(lessonById('n4-1')); if (q.type === 'order') return q; } }", 'order-hint'),
        ]:
            q = await s.p.evaluate(PUT_Q, gen)
            if not q: s.issues.append(f'B: 문제 못 만듦 {gen[:40]}'); continue
            await s.ev("(() => { const q = RUN.q; const w = q.input === 'numpad' ? String(Number(q.ans) + 1) : q.input === 'choice' ? q.opts.find(o => String(o) !== String(q.ans)) : 'zz'; if (q.input === 'numpad') { RUN.typed = w; } answer(w); })()")
            await s.p.wait_for_timeout(200)
            h = await s.ev("(() => { const f = document.querySelector('#fb'); return { html:f ? f.innerHTML : '', text:f ? f.textContent : '' }; })()")
            ok = ('class="frames"' in h['html']) if want == 'frames' else ('order-hint' in h['html'])
            print('B', q['type'], q['prompt'][:30], '→', h['text'][:90].replace('\n', ' '))
            s.expect(ok, f"B: {q['type']} 그림 힌트 없음")
            await s.shot(f"B_{q['type']}")
            await s.ev("(() => { go('home'); RUN = null; })()")

        # C
        r = await s.ev(r"""(() => {
          const t = todayKey(); S.wrong = S.wrong.filter(w => w.subj !== 'eng');
          for (let i = 0; i < 400 && S.wrong.filter(w => w.subj === 'eng').length < 20; i++) { const q = lessonQ(lessonById('e4-2')); if (q.input !== 'build' || S.wrong.some(w => w.id === q.key)) continue;
            S.wrong.push({ id:q.key, subj:'eng', q, due:addDays(t, -1), streak:0, misses:3, added:addDays(t, -5), last:addDays(t, -1) }); }
          const out = [];
          for (const n of [10, 24]) { S.wrong.forEach(w => { w.served = null; }); const qs = genReview(n);
            out.push({ n, len:qs.length, build:qs.filter(q => q.subj === 'eng' && q.input === 'build').length, eng:qs.filter(q => q.subj === 'eng').length, kor:qs.filter(q => q.subj === 'kor').length, math:qs.filter(q => q.subj === 'math').length }); }
          return out; })()""")
        print('C 복습 판', r)
        for x in r:
            cap = 3 if x['n'] >= 20 else 2
            s.expect(x['len'] == x['n'], f"C: 복습 판 문제 수 {x}")
            s.expect(x['build'] <= cap, f"C: 낱말 만들기 {x['build']}개 (최대 {cap})")
            s.expect(x['eng'] <= -(-x['n'] // 2), f"C: 영어가 절반 넘음 {x}")

        # D 태블릿 가로에서 힌트가 화면 안에
        await s.p.set_viewport_size({'width': 1280, 'height': 800})
        q = await s.p.evaluate(PUT_Q, "() => { for (let i = 0; i < 500; i++) { const q = lessonQ(lessonById('m4-2')); if (/^make10/.test(q.type)) return q; } }")
        await s.ev("(() => { const q = RUN.q; const w = q.input === 'numpad' ? String(Number(q.ans) + 1) : q.opts.find(o => String(o) !== String(q.ans)); if (q.input === 'numpad') RUN.typed = w; answer(w); })()")
        await s.p.wait_for_timeout(200)
        over = await s.ev("(() => { const f = document.querySelector('#fb .frames'); if (!f) return 'none'; const r = f.getBoundingClientRect(); return r.right > innerWidth + 1 ? 'x' : 'ok'; })()")
        s.expect(over == 'ok', f'D: 태블릿 가로에서 10칸 힌트 {over}')
        await s.shot('D_tab_make10')

if __name__ == '__main__': asyncio.run(main())
