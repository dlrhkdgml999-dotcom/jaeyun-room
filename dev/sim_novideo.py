"""12/16 오빠 "가끔 재윤이 강의 영상이 없는 날이 있대" — 영상 없는 날이 며칠, 왜 생기는지 잰다.
사용: python3 sim_novideo.py [일=60] [기준=0]
  실제 정답률(11/26 기록: 국어 .8 · 수학 .76 · 영어 .6)로, 판 여는 순서는 날마다 섞음.
  하루를 시작할 때 수학·국어 각각 '새 강의가 없는 까닭'을 적고, 그날 실제로 강의를 봤는지 센다.
  기준을 주면(예: 3) 영상 없는 날이 그보다 많을 때 issues에 남긴다 (run_all용)."""
import asyncio, sys, random
sys.path.insert(0, '.')
from harness import Sim
from sim_retry import FAST, DAY

WHY = r"""
(() => {
  const o = {};
  ['math','kor'].forEach(s => {
    const c = curr(s), u = CURRS[s].units[c.unit], l = currentLesson(s);
    let why = 'ok';
    if (!u) why = '코스끝';
    else if (c.test) why = c.prep ? '평가준비' : '단원평가';
    else if (!l || !l.ebs || !l.ebs.length) why = '차시강의없음';
    else if (!dueLecture(s)) why = '이미본강의';
    o[s] = { why, due: dueLecture(s), extra: typeof extraLectureOf === 'function' ? extraLectureOf(s) : null, label: currLabel(s) };
  });
  return o;
})()
"""

async def main():
    days = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    random.seed(int(sys.argv[3]) if len(sys.argv) > 3 else 1216)
    async with Sim('V_영상없는날') as s:
        await s.click('[data-a="start"]')
        await s.ev(FAST)
        none, why_cnt, subj_cnt, out, xcnt = 0, {}, {'math': 0, 'kor': 0}, [], 0
        for d in range(days):
            order = ['kor', 'math', 'eng', 'rev']; random.shuffle(order)
            await s.ev(f"window.__order = {order!r}")
            w = await s.ev(WHY)
            log = await s.p.evaluate(f"({DAY})({{eng:.6, kor:.8, math:.76, rev:.78}})")
            if log['errs']: s.issues.append((d, log['errs'][:3]))
            lec = log.get('lec')
            if lec: subj_cnt[lec['s']] += 1; xcnt += 1 if lec.get('x') else 0
            else:
                none += 1
                key = f"수학 {w['math']['why']} + 국어 {w['kor']['why']}"
                why_cnt[key] = why_cnt.get(key, 0) + 1
            out.append(f"D{d+1:02d} {('📺 ' + ('보충 ' if lec.get('x') else '') + lec['s'] + str(lec['n'])) if lec else '❌ 영상 없음'} | 수학 {w['math']['why']} · 국어 {w['kor']['why']} | {w['math']['label']} / {w['kor']['label']}")
            await s.ev("(S.dayOffset = (S.dayOffset || 0) + 1, RUN = null, save())")
        print(*out, sep='\n')
        print(f"\n영상 없는 날: {none} / {days}일  (수학 강의 {subj_cnt['math']}편 · 국어 강의 {subj_cnt['kor']}편, 그중 오늘의 영상(보충) {xcnt}편)")
        for k, v in sorted(why_cnt.items(), key=lambda x: -x[1]): print(f"  {v}일: {k}")
        if limit and none > limit: s.issues.append(f'영상 없는 날 {none}일 (기준 {limit}일)')

    # B. 두 과목 다 '다시 하는 차시'인 날 → 그 차시 강의 한 번 더 (차시마다 한 번만), 진도 번갈아 순서엔 안 셈
    async with Sim('V2_한번더') as s:
        await s.click('[data-a="start"]')
        await s.ev(FAST)
        r = await s.ev(r"""(() => {
          const out = {};
          const setup = () => ['math','kor'].forEach(k => { const c = curr(k); c.unit = 1; c.lesson = 0; c.test = false; c.prep = null;
            const l = currentLesson(k); (l.ebs || []).forEach(n => c.seen[n] = { d:addDays(todayKey(), -1), mins:29 }); c.done[l.id] = { date:addDays(todayKey(), -1), rate:50, tries:1, pass:false, passN:0 }; });
          setup(); delete day().lec; const d1 = planLecture(day());
          out.d1 = d1 && { s:d1.s, n:d1.n, x:d1.x, kind:d1.kind };
          out.lessonOf = d1 && currentLesson(d1.s).ebs;
          // 그날 그 과목 판 → 시작 화면 버튼이 '오늘의 영상'
          ACT.board({ dataset:{ k:d1.s } }); out.btn = (document.querySelector('[data-a="begin"]') || {}).textContent; out.box = !!document.querySelector('.lec-box');
          const b = RUN.b; out.xlec = b.xlec; out.n = b.qs.length;
          LECW = { s:d1.s, n:b.xlec, at:Date.now() - 30 * 60000, opt:true, k:RUN.k }; go('lecwait'); ACT.lecdone({ dataset:{ sure:'1' } });
          out.done = day().lec.done; out.rw = Object.keys(curr(d1.s).rw || {});
          // 다음 날: 같은 차시를 또 다시 해도 이 과목은 한 번 더 보기 없음
          go('home'); RUN = null; S.dayOffset = (S.dayOffset || 0) + 1; save(); out.recent = recentLecSubjs(6);
          const d2 = planLecture(day()); out.d2 = d2 && { s:d2.s, n:d2.n, kind:d2.kind };
          return out; })()""")
        print('B', r)
        s.expect(r['d1'] and r['d1']['x'] and r['d1']['kind'] == 'again', f"B: 다시 하는 차시 날 오늘의 영상 없음 {r['d1']}")
        s.expect(r['d1'] and r['d1']['n'] in (r['lessonOf'] or []), 'B: 한 번 더 보는 강의가 그 차시 강의가 아님')
        s.expect('오늘의 영상' in (r['btn'] or '') and r['box'], f"B: 시작 화면에 오늘의 영상 버튼·상자 없음 ({r['btn']})")
        s.expect(r['done'] and r['rw'], 'B: 다 본 뒤 done·rw 안 남음')
        s.expect(r['recent'] == [], f"B: 보충 영상이 번갈아 순서에 들어감 {r['recent']}")
        s.expect(not r['d2'] or r['d2']['s'] != r['d1']['s'], f"B: 같은 차시 한 번 더 보기가 두 번 {r['d2']}")

if __name__ == '__main__': asyncio.run(main())
