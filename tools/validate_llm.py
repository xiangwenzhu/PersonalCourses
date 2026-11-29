#!/usr/bin/env python3
"""校验系列课程 HTML：JS 语法 / 属性内双引号 / 重复 id / 测验一致性 / h2与data-title一致"""
import re, subprocess, sys, os, tempfile

def check(path):
    errs = []
    s = open(path, encoding='utf-8').read()

    # 1. script 语法
    scripts = re.findall(r'<script>(.*?)</script>', s, re.S)
    if not scripts:
        errs.append('没有 <script> 块')
    for i, js in enumerate(scripts):
        with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False, encoding='utf-8') as f:
            f.write(js); tmp = f.name
        r = subprocess.run(['node', '--check', tmp], capture_output=True, text=True)
        os.unlink(tmp)
        if r.returncode != 0:
            errs.append(f'script[{i}] 语法错误:\n{r.stderr.strip()[:600]}')

    # 2. 属性值内的 ASCII 双引号
    for tag in re.findall(r'<[a-zA-Z][^<>]*>', s):
        stripped = re.sub(r'=\s*"[^"]*"', '', tag)
        if '"' in stripped:
            errs.append('属性内疑似裸双引号: ' + tag[:120])

    # 3. 重复 id
    ids = re.findall(r'id="([^"]+)"', s)
    dup = {x for x in ids if ids.count(x) > 1}
    if dup:
        errs.append('重复 id: ' + ', '.join(sorted(dup)))

    # 4. 测验一致性（仅课程页）
    is_lesson = 'data-mode="paged"' in s
    quizzes = re.findall(r'<div class="widget quiz" data-answer="(\d+)">', s)
    m = re.search(r'测验 (\d+) / (\d+)', s)
    if is_lesson and quizzes and not m:
        errs.append('有测验但缺 score 初始文本「测验 0 / N」')
    if m and quizzes and int(m.group(2)) != len(quizzes):
        errs.append(f'score 分母 {m.group(2)} 与 quiz 数 {len(quizzes)} 不一致')
    for qm in re.finditer(r'<div class="widget quiz" data-answer="(\d+)">(.*?)<div class="feedback">', s, re.S):
        n_opt = len(re.findall(r'class="opt"', qm.group(2)))
        if int(qm.group(1)) >= n_opt:
            errs.append(f'data-answer={qm.group(1)} 超出选项数 {n_opt}')

    # 5. h2 与 data-title 一致
    for sec in re.finditer(r'<section class="chapter"[^>]*data-title="([^"]*)"[^>]*>\s*<h2>(.*?)</h2>', s, re.S):
        if sec.group(1).strip() != sec.group(2).strip():
            errs.append(f'h2 与 data-title 不一致: {sec.group(1)[:30]}')

    # 6. 必备结构（仅课程页）
    if is_lesson:
        for token, msg in [('class="tldr"', 'tldr'),
                           ('class="reveal"', '给家长的话 reveal'), ('series-link', 'series-link'),
                           ('llm-transformer.html', '系列入口链接')]:
            if token not in s:
                errs.append('缺 ' + msg)
    return errs

if __name__ == '__main__':
    bad = 0
    for p in sys.argv[1:]:
        errs = check(p)
        if errs:
            bad += 1
            print(f'✗ {p}')
            for e in errs:
                print('   - ' + e)
        else:
            print(f'✓ {p}')
    sys.exit(1 if bad else 0)
