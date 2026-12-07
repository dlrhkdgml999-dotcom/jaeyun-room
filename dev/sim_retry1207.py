# 12/7 단원 평가 재도전 사다리 + 차시 막힘 풀기 검증 (진짜 화면을 눌러서)
#  A 첫 평가 떨어짐 → 평가 준비 연습 판(틀린 차시 위주, 개념 카드 없이 바로 문제) → 두 번째 평가 70%
#  B 두 번째도 떨어짐 → 연습 → 세 번째는 점수 상관없이 끈기 메달 + 오빠 '확인할 일'
#  C 예전 기록(testTry 없음, 같은 단원 5번 떨어짐) → 다음 평가가 끈기 메달
#  D 차시: 세 번 못 넘으면 네 번째 판은 넘어감
#  E 오빠가 진도를 옮기면 도전 횟수·연습이 지워짐
#  F 화면: 태블릿 가로·세로·폰에서 안내·결과 카드가 한 화면, 가로 넘침 없음
import asyncio, sys
sys.path.insert(0, '.')
from harness import Sim

async def play_board(s, k, right_ratio):
    """판 하나를 진짜로 누르며 품: 앞쪽 right_ratio만큼 한 번에, 나머지는 두 번 틀리고 넘김"""
    await s.ev("go('home')"); await s.p.wait_for_timeout(150)
    await s.click(f'[data-k="{k}"]'); await s.p.wait_for_timeout(250)
    intro = await s.ev("document.querySelector('.lesson-card') ? document.querySelector('.lesson-card').innerText : ''")
    btn = await s.ev("document.querySelector('[data-a=begin]').innerText")
    await s.click('[data-a="begin"]'); await s.p.wait_for_timeout(150)
    await s.through_lecture()
    n = await s.ev("RUN.b.qs.length"); i = 0
    while await s.screen() == 'q' and i < 40:
        await s.answer(None if i < round(n * right_ratio) else 'twice'); i += 1
    if await s.screen() == 'dict':
        await s.ev("day().dict.idx = 10; ACT.skipphoto()"); await s.p.wait_for_timeout(200)
    if await s.screen() == 'write':
        await s.click('[data-a="writeskip"]'); await s.p.wait_for_timeout(200)
    card = await s.ev("document.querySelector('.lesson-card') ? document.querySelector('.lesson-card').innerText : ''")
    res = await s.ev(f"day().boards['{k}'].cur && day().boards['{k}'].cur.result")
    return intro, btn, card, res, n

async def next_day(s):
    await s.ev("S.dayOffset = (S.dayOffset || 0) + 1; RUN = null; save(); go('home')"); await s.p.wait_for_timeout(150)

async def main():
    async with Sim('R_재도전1207') as s:
        await s.click('[data-a="start"]'); await s.p.wait_for_timeout(200)
        await s.ev("window.__noListenWait = true")
        # 영어 1단원 평가 날로
        await s.ev("(() => { const c = curr('eng'); c.unit = 0; c.lesson = 0; c.test = true; c.testTry = 0; c.prep = null; save(); go('home'); })()")
        kid = await s.ev("boardKid('eng').tag")
        s.expect(kid == '🏆 단원 평가', f'첫 화면 표: {kid}')

        # ---------- A ----------
        intro, btn, card, res, n = await play_board(s, 'eng', .5)
        s.expect('10문제' in intro, f'첫 도전 안내: {intro}')
        s.expect(res and res['test'] and not res['pass'], f'첫 평가가 떨어져야 함: {res}')
        s.expect('헷갈린 것' in card, f'떨어진 결과 카드: {card}')
        st = await s.ev("({ t:curr('eng').testTry, p:curr('eng').prep })")
        s.expect(st['t'] == 1 and st['p'] and st['p']['l'], f'도전 횟수·연습 차시: {st}')
        await next_day(s)
        s.expect(await s.ev("boardKid('eng').tag") == '💪 평가 준비', '다음 날 첫 화면 표가 평가 준비가 아님')
        s.expect('평가 준비 연습' in await s.ev("boardSub('eng')"), '엄마용 판 설명에 평가 준비 연습이 없음')
        # 연습 판: 개념 카드·강의 없이 바로 문제, 틀린 차시 위주
        await s.click('[data-k="eng"]'); await s.p.wait_for_timeout(250)
        b = await s.ev("({ prep:RUN.b.cur.prep, test:RUN.b.cur.test, n:RUN.b.qs.length, ls:RUN.b.qs.map(q => q.lesson), miss:curr('eng').prep.l, btn:document.querySelector('[data-a=begin]').innerText, intro:document.querySelector('.lesson-card').innerText })")
        s.expect(b['prep'] and not b['test'], f'연습 판 표시: {b}')
        s.expect(8 <= b['n'] <= 12, f'연습 판 문제 수 {b["n"]}')
        share = sum(1 for l in b['ls'] if l in b['miss']) / max(1, b['n'])
        s.expect(share >= .55, f'틀린 차시 비율 {share:.2f}')
        s.expect(b['btn'].strip() == '시작!', f'연습 판 시작 버튼: {b["btn"]}')
        s.expect('평가 준비 연습' in b['intro'], f'연습 판 안내: {b["intro"]}')
        await s.p.set_viewport_size({'width': 1280, 'height': 800}); await s.p.wait_for_timeout(200)
        await s.overflow('연습 안내 태블릿 가로'); await s.shot('prep_intro_land')
        h = await s.ev("document.documentElement.scrollHeight"); s.expect(h <= 820, f'연습 안내 태블릿 가로 높이 {h}')
        await s.p.set_viewport_size({'width': 384, 'height': 832}); await s.p.wait_for_timeout(150)
        await s.ev("go('home')")
        intro, btn, card, res, n = await play_board(s, 'eng', .4)
        s.expect(res and res.get('prep'), f'연습 판 결과: {res}')
        s.expect('다시 도전' in card, f'연습 끝 카드: {card}')
        s.expect(await s.ev("curr('eng').prep") is None and await s.ev("curr('eng').test"), '연습 뒤 평가로 안 돌아감')
        s.expect(await s.ev("curr('eng').unit") == 0, '연습 판이 진도를 넘김')
        await next_day(s)
        # 두 번째 평가 70%: 9/12 맞히면 통과여야 하지만 여기서는 떨어뜨림
        intro, btn, card, res, n = await play_board(s, 'eng', .5)
        s.expect('2번째' in intro and '9문제' in intro, f'두 번째 도전 안내: {intro}')
        s.expect(res and not res['pass'] and res['tries'] == 2, f'두 번째 평가: {res}')

        # ---------- B ----------
        await next_day(s); await play_board(s, 'eng', .5)
        await next_day(s)
        await s.ev("S.notes = S.notes.filter(n => n.act !== 'grit'); save()")
        intro, btn, card, res, n = await play_board(s, 'eng', .25)
        s.expect('3번째' in intro and '끈기 메달' in intro, f'세 번째 도전 안내: {intro}')
        s.expect(res and res['pass'] and res['grit'], f'세 번째는 끈기 메달: {res}')
        s.expect('끈기 메달' in card, f'끈기 메달 카드: {card}')
        st = await s.ev("({ u:curr('eng').unit, t:curr('eng').test, tr:curr('eng').testTry, m:curr('eng').medals.length })")
        s.expect(st['u'] == 1 and not st['t'] and st['tr'] == 0 and st['m'] == 1, f'끈기 메달 뒤 진도: {st}')
        todo = await s.ev("todoNotes('oppa').map(n => n.text)")
        s.expect(any('끈기 메달' in t for t in todo), f'오빠 확인할 일에 끈기 메달 없음: {todo}')
        await s.p.set_viewport_size({'width': 800, 'height': 1280}); await s.p.wait_for_timeout(200)
        await s.overflow('끈기 메달 태블릿 세로'); await s.shot('grit_port')
        await s.p.set_viewport_size({'width': 384, 'height': 832}); await s.p.wait_for_timeout(150)
        # 첫 도전에 80%면 바로 통과 (그 다음 단원 평가)
        await next_day(s)
        await s.ev("(() => { const c = curr('eng'); c.test = true; c.lesson = 0; c.testTry = 0; c.prep = null; save(); })()")
        intro, btn, card, res, n = await play_board(s, 'eng', .9)
        s.expect(res and res['pass'] and not res.get('grit') and res['tries'] == 1, f'첫 도전 통과: {res}')

        # ---------- C 예전 기록 ----------
        await next_day(s)
        await s.ev("""(() => { const c = curr('math'); c.unit = 1; c.lesson = 0; c.test = true; delete c.testTry; c.prep = null;
          c.tests = c.tests.concat([0,1,2,3,4].map(i => ({ unit:1, rate:60, date:'2026-11-2' + i, pass:false }))); save(); })()""")
        s.expect(await s.ev("testTryOf('math')") == 5, '예전 기록 떨어진 횟수 세기')
        intro, btn, card, res, n = await play_board(s, 'math', .3)
        s.expect(res and res['pass'] and res['grit'], f'예전 기록 5번 떨어짐 → 끈기 메달: {res}')
        s.expect('6번째' in intro and '끈기' in intro, f'예전 기록 안내: {intro}')

        # ---------- D 차시 막힘 ----------
        await next_day(s)
        await s.ev("(() => { const c = curr('kor'); c.unit = 0; c.lesson = 0; c.test = false; c.done = {}; S.pace = 'normal'; S.ebsOn = Object.assign({}, S.ebsOn, { kor:false, math:false }); save(); })()")
        lid0 = await s.ev("currentLesson('kor').id")
        rs = []
        for d in range(4):
            intro, btn, card, res, n = await play_board(s, 'kor', .2)
            rs.append((res or {}).get('pass')); await next_day(s)
            if await s.ev("currentLesson('kor').id") != lid0: break
        s.expect(rs == [False, False, False, True], f'차시 막힘 풀기: {rs}')
        s.expect(await s.ev("currentLesson('kor').id") != lid0, '네 번째 판 뒤에도 같은 차시')
        # 두 번 못 넘은 뒤 60%면 통과
        lid1 = await s.ev("currentLesson('kor').id")
        await s.ev(f"curr('kor').done['{lid1}'] = {{ tries:2, passN:0, pass:false, rate:40 }}; save()")
        res = await s.ev(f"""(() => {{ const c = curr('kor'); const items = Array.from({{ length:10 }}, (_, i) => ({{ key:'x' + i, first:i < 6, l:'{lid1}' }}));
          return judgeCurriculum({{ cur:{{ subj:'kor', test:false, unit:c.unit, lesson:'{lid1}', items }} }}); }})()""")
        s.expect(res and res['pass'], f'두 번 못 넘은 뒤 60%: {res}')
        res = await s.ev("""(() => { const c = curr('kor'), l = currentLesson('kor'); c.done[l.id] = { tries:1, passN:0, pass:false, rate:40 };
          const items = Array.from({ length:10 }, (_, i) => ({ key:'y' + i, first:i < 6, l:l.id }));
          return judgeCurriculum({ cur:{ subj:'kor', test:false, unit:c.unit, lesson:l.id, items } }); })()""")
        s.expect(res and not res['pass'], f'한 번 못 넘은 뒤 60%는 아직 연습: {res}')

        # ---------- E 진도 옮기기 ----------
        await s.ev("(() => { const c = curr('eng'); c.test = true; c.testTry = 2; c.prep = { l:['x'], d:'x' }; save(); })()")
        await s.adult('oppa')
        sel = await s.ev("(() => { const e = document.querySelector('[data-a=\"currjump\"][data-v=\"eng\"], select[data-v=\"eng\"]'); return e ? e.outerHTML.slice(0, 60) : null; })()")
        if sel:
            await s.ev("(() => { const e = document.querySelector('[data-a=\"currjump\"][data-v=\"eng\"], select[data-v=\"eng\"]'); e.value = '0|1|0'; e.dispatchEvent(new Event('change', { bubbles:true })); })()")
            await s.p.wait_for_timeout(200)
            st = await s.ev("({ t:curr('eng').testTry, p:curr('eng').prep, test:curr('eng').test })")
            s.expect(st['t'] == 0 and st['p'] is None and not st['test'], f'진도 옮기기 뒤: {st}')
        else:
            s.issues.append('오빠 탭 진도 옮기기 칸을 못 찾음')
        s.log.append(('end', await s.ev("curr('eng').tests.map(t => [t.unit, t.rate, t.pass, t.tries])")))
        print('영어 평가 기록:', s.log[-1])

if __name__ == '__main__': asyncio.run(main())
