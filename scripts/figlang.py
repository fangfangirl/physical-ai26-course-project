"""FIG_LANG=en 時，把圖裡的中文文字換成英文，並把輸出改存到 report_en/figures。
用法：在繪圖腳本 import matplotlib 之後加一行 `import figlang`（scripts/ 在 sys.path 即可）。
沒有對照的中文會印出 [figlang] MISSING，補到下面的 RULES。"""
import os, re
EN = os.environ.get('FIG_LANG') == 'en'
N = {'綠色橋形': 'Green bridge', '藍色圓柱（橫放）': 'Blue cylinder (lying)', '紅色三角柱': 'Red triangular prism', '綠色': 'Green', '藍色': 'Blue', '紅色': 'Red',
     '綠': 'Green', '藍': 'Blue', '紅': 'Red'}
RULES = [  # (regex, replacement)；依序套用
    (r'^\((\d)\) 開始$', lambda m: f'({m[1]}) Start'), (r'^\((\d)\) 夾起藍色$', lambda m: f'({m[1]}) Grasp blue'), (r'^\((\d)\) 藍色放入箱中$', lambda m: f'({m[1]}) Blue in box'),
    (r'^\((\d)\) 夾起紅色$', lambda m: f'({m[1]}) Grasp red'), (r'^\((\d)\) 搬運紅色$', lambda m: f'({m[1]}) Carry red'), (r'^\((\d)\) 夾起綠色$', lambda m: f'({m[1]}) Grasp green'),
    (r'^\((\d)\) 搬運綠色$', lambda m: f'({m[1]}) Carry green'), (r'^\((\d)\) 完成$', lambda m: f'({m[1]}) Done'),
    (r'^(\d+) 步：每步降 ([\d.]+) cm$', lambda m: f'{m[1]} steps: {m[2]} cm per step'), (r'^下降階段內的步數$', 'Steps in descent phase'), (r'^手的目標高度 \(cm\)$', 'Target hand height (cm)'),
    (r'^\(b\) 下降階段長度隨機 120–180 步$', '(b) Descent length drawn from 120–180 steps'),
    (r'^懸停點隨機落在 ±3 cm 內$', 'Hover point drawn within ±3 cm'), (r'^下降時修正回積木正上方$', 'Corrected to directly above the block'), (r'^積木$', 'Block'),
    (r'^\(a\) 懸停點偏移（俯視）$', '(a) Hover offset (top view)'), (r'^\(b\) 下降階段長度$', '(b) Descent length'), (r'^(\d+) 步$', lambda m: f'{m[1]} steps'),
    (r'^隨機範圍 120–180 步（150 × 0.8–1.2）$', 'Random range 120–180 steps (150 × 0.8–1.2)'), (r'^下降階段$', 'Descent phase'),
    (r'^x \(m\)　→ 往收納箱$', 'x (m)  → toward the box'), (r'^y \(m\)　↓ 離手臂底座越遠$', 'y (m)  ↓ farther from the arm base'),
    (r'^(綠色|藍色|紅色)：合爪(前|後)$', lambda m: f'{N[m[1]]}: {"before" if m[2]=="前" else "after"} closing'), (r'^課程原版$', 'Course original'), (r'^最終版本$', 'Final version'),
    (r'^積木移動 ([\d.]+) cm$', lambda m: f'Block moved {m[1]} cm'), (r'^藍色虛線 = 合爪前積木的左右緣與下緣（前後兩格位置相同）。固定的前方相機。$', 'Blue dashed lines = left/right/bottom edges of the block before closing (same position in both columns). Fixed front camera.'),
    (r'^(綠|藍|紅)$', lambda m: N[m[1]]), (r'^(綠|藍|紅)\n(\(.*\))$', lambda m: f'{N[m[1]]}\n{m[2]}'),
    (r'^(綠色橋形|藍色圓柱（橫放）|紅色三角柱)：原版偏離中心 ([\d.]+) cm$', lambda m: f'{N[m[1]]}:\noriginal aim {m[2]} cm off center'),
    (r'^俯視示意（x 向右、y 向上）。白點：.*$', 'Top view (x right, y up). White dot: block center (final aim); red ×: original aim; dark: the two fingers at the original wrist angle; black square: model origin.'),
    (r'^俯視示意（x 向右、y 向上）。綠：.*$', 'Top view (x right, y up). Green: block (rotated 18.5°); white dot: block center; red ×: aim point; dark: finger pads.'),
    (r'^綠色橋形（高 6.4 cm）$', 'Green bridge (6.4 cm tall)'), (r'^藍色圓柱（橫放，直徑 3.6 cm）$', 'Blue cylinder (lying, 3.6 cm diameter)'), (r'^紅色三角柱（高 3.5 cm）$', 'Red triangular prism (3.5 cm tall)'),
    (r'^桌面$', 'Table'), (r'^要求的 panda_hand\n（0–2 cm）$', 'Requested panda_hand\n(0–2 cm)'),
    (r'^實際的 panda_hand\n（約 ([\d.]+) cm）$', lambda m: f'Actual panda_hand\n(about {m[1]} cm)'),
    (r'^panda_hand\n（控制點）$', 'panda_hand\n(control point)'), (r'^指墊中心$', 'Pad center'),
    (r'^原版\n高度：相對積木原點 \(cm\)$', 'Original\nHeight above block origin (cm)'), (r'^最終\n高度：相對積木原點 \(cm\)$', 'Final\nHeight above block origin (cm)'),
    (r'^(綠色|藍色|紅色)積木：失敗 (\d+)／(\d+)$', lambda m: f'{N[m[1]]} block: {m[2]} / {m[3]} failed'), (r'^X（公尺）$', 'X (m)'), (r'^Y（公尺）$', 'Y (m)'), (r'^失敗率$', 'Failure rate'),
    (r'^① 原版：手腕 22°$', '① Original: wrist 22°'), (r'^② 曾用：手腕 90°$', '② Tried: wrist 90°'), (r'^③ 最終：手腕 18.5°$', '③ Final: wrist 18.5°'),
    (r'^瞄準點偏離中心 2.6 cm\n指墊落在積木邊緣$', 'Aim 2.6 cm off center\npads land on the block edge'),
    (r'^瞄準點偏離中心，指墊夾在角上\n積木被夾歪$', 'Aim off center, pads grip the corners\nblock is squeezed crooked'),
    (r'^瞄準中心，兩指平貼兩個相對的面$', 'Aim at center,\nboth pads flat on opposite faces'),
    (r'^固定步數$', 'Fixed step count'), (r'^移動$', 'Move'), (r'^合爪$', 'Close'), (r'^已到達指定高度$', 'Height reached'), (r'^降到固定高度$', 'To fixed height'), (r'^等待$', 'Wait'), (r'^下降$', 'Descend'), (r'^已到達目標$', 'Target reached'), (r'^固定步數結束$', 'Fixed steps end'),
    (r'^依狀態切換$', 'State-based switching'), (r'^穩定後即切換（連續 5–15 步）；到達指定高度且穩定才合爪$', 'Switch once settled (5–15 steps); close at target height'), (r'^時間$', 'Time'),
    (r'^搬綠色橋形$', 'Carrying green bridge'), (r'^搬藍色圓柱$', 'Carrying blue cylinder'), (r'^搬紅色三角柱$', 'Carrying red triangular prism'),
    (r'^收納箱\n邊緣高 10.9 cm$', 'Storage box\nrim height 10.9 cm'), (r'^桌上其他積木\n([\d.]+) cm$', lambda m: f'Other block\n{m[1]} cm'),
    (r'^抬 (\d+) cm$', lambda m: f'Lift {m[1]} cm'), (r'^抬起後積木底部$', 'Block bottom after lift'), (r'^離桌面高度 \(cm\)$', 'Height above table (cm)'),
    (r'^箱子長邊方向 \(cm\)$', 'Box long axis (cm)'), (r'^\(a\) 箱內落點（俯視）$', '(a) Drop position in box (top view)'),
    (r'^虛線圈 = 原版，實心 = 最終\n紅、藍落點距離 4.1 → 12.0 cm$', 'Dashed = original, solid = final\nRed–blue drop distance 4.1 → 12.0 cm'),
    (r'^\(b\) 成功判定範圍（俯視）$', '(b) Success region (top view)'), (r'^紅虛線 = 原版（超出箱壁）$', 'Red dashed = original (beyond box wall)'),
    (r'^綠色 = 任務評分條件$', 'Green = task scoring condition'), (r'^灰框 = 收納箱外緣$', 'Gray frame = outer edge of box'),
    (r'^rollout 成功$', 'rollout success'), (r'^rollout 失敗$', 'rollout failure'),
    (r'^① 位置：12×12 格，每格 ≥3 集才算覆蓋\n（以紅色方塊為例；藍、綠各有一張）$', '① Position: 12×12 cells, covered with ≥3 episodes\n(red block shown; blue and green have one each)'),
    (r'^y \(m\)　上方靠近手臂底座$', 'y (m)  (top = near the arm base)'),
    (r'^② 燈光：5×5 格，每格 ≥5 集才算覆蓋$', '② Lighting: 5×5 cells, covered with ≥5 episodes'), (r'^燈光強度（對數刻度）$', 'Light intensity (log scale)'), (r'^色溫 \(K\)$', 'Color temperature (K)'),
    (r'^黑框外 = 超出訓練範圍\n→ 覆蓋外$', 'Outside black frame =\nout of training range'),
    (r'^③ 每一集：紅、藍、綠位置＋燈光\n四項都在覆蓋格子裡？$', '③ Per episode: are red, blue, green\npositions + lighting all in covered cells?'),
    (r'^共 (\d+) 集，成功 (\d+) 集$', lambda m: f'{m[1]} episodes, {m[2]} succeeded'),
    (r'^全部都是 → 覆蓋內$', 'All yes → inside coverage'), (r'^(\d+) 集\n成功 (\d+)（(\d+%)）$', lambda m: f'{m[1]} episodes\n{m[2]} succeeded ({m[3]})'),
    (r'^任一項不是 → 覆蓋外$', 'Any no → outside coverage'),
    (r'^(\d+) 集，成功 (\d+)（(\d+%)）\n只有燈光 (\d+)｜兩者 (\d+)｜只有位置 (\d+)$', lambda m: f'{m[1]} episodes, {m[2]} succeeded ({m[3]})\nlighting only {m[4]} | both {m[5]} | position only {m[6]}'),
    (r'^藍色格子裡的數字 = nodwell_v3 有幾集從這格開始；黑點和叉 = 評估時的起始條件$', 'Number in a blue cell = nodwell_v3 episodes starting in it; black dots and crosses = evaluation start conditions'),
    (r'^手臂底座（上方）$', 'Arm base (top)'), (r'^收納箱（右側）$', 'Storage box (right)'), (r'^位置情境（俯視）$', 'Position scenarios (top view)'),
    (r'^實心小框：公開評估 ±3 cm\n虛線框：較寬位置 ±12 cm　(.*)\n黑框綠底：整個桌面（= 訓練範圍 39×41 cm）　(.*)\n另有只改間距的兩組（圖上不畫）：\n近距離 8-10 cm　(.*)　　遠距離 10 cm 以上　(.*)$',
     lambda m: f'Solid small box: public evaluation ±3 cm\nDashed box: wider position ±12 cm  {m[1]}\nBlack box, green fill: whole table (= training range 39×41 cm)  {m[2]}\nTwo more sets vary spacing only (not drawn):\nclose 8-10 cm  {m[3]}    far ≥10 cm  {m[4]}'),
    (r'^訓練資料\n= 公開評估\n\n強度 2500-8000\n色溫 3000-6500 K$', 'Training data\n= public eval\n\n2500-8000\n3000-6500 K'),
    (r'^暖色　(.*)$', lambda m: f'Warm  {m[1]}'), (r'^冷色　(.*)$', lambda m: f'Cool  {m[1]}'), (r'^偏暗\n(.*)$', lambda m: f'Dim\n{m[1]}'), (r'^極暗\n(.*)$', lambda m: f'Very dark\n{m[1]}'),
    (r'^偏亮\n(.*)$', lambda m: f'Bright\n{m[1]}'), (r'^超亮\n(.*)$', lambda m: f'Very bright\n{m[1]}'),
    (r'^困難組合（紫框燈光 \+ 較寬位置）　(.*)$', lambda m: f'Hard combo (purple lighting + wider position)  {m[1]}'), (r'^固定 3000 K　(.*)$', lambda m: f'Fixed 3000 K  {m[1]}'),
    (r'^色溫 K（小 = 偏黃，大 = 偏藍）$', 'Color temperature K (low = yellow, high = blue)'), (r'^燈光情境$', 'Lighting scenarios'),
    (r'^數字為改進後模型的成功 / 集數（temporal ensemble、阻尼 10）。這些情境是我們自己定義的，不是課程評分條件。$', 'Numbers are successes / episodes of the improved model (temporal ensemble, damping 10). These scenarios are our own, not the course scoring conditions.'),
    (r'^收納箱$', 'Storage box'), (r'^手臂底座$', 'Arm base'), (r'^圓桌直徑約 123 cm（只畫靠手臂的一半）$', 'Round table, about 123 cm diameter (only the half near the arm)'),
    (r'^\(a\) 桌面$', '(a) Table'), (r'^y 下限 0.64：手肘會碰到後方窗戶$', 'y min 0.64: elbow hits the window behind'), (r'^y 上限 1.05：1.15 部分到不了$', 'y max 1.05: parts of 1.15 unreachable'),
    (r'^x 下限 3.21：手會被收納箱擋住$', 'x min 3.21: hand blocked by the box'), (r'^x 上限 3.60：3.76 在桌邊失敗$', 'x max 3.60: 3.76 fails at the table edge'),
    (r'^\(b\) 收集範圍放大：39×41 cm，12×12 格（每格約 3.3 cm）$', '(b) Enlarged collection range: 39×41 cm, 12×12 cells (about 3.3 cm each)'),
    (r'^最終收集範圍（三色共用）$', 'Final collection range (all three colors)'), (r'^課程收集預設（各色 ±5 cm）$', 'Course default collection (±5 cm per color)'), (r'^公開評估起點（各色 ±3 cm）$', 'Public evaluation starts (±3 cm per color)'),
]
CJK = re.compile(r'[　-〿一-鿿＀-￯①②③]')
def tr(s):
    for pat, rep in RULES:
        m = re.match(pat, s, re.S)
        if m: return rep(m) if callable(rep) else rep
    if CJK.search(s): print('[figlang] MISSING:', repr(s))
    return s
if EN:
    from matplotlib.text import Text
    from matplotlib.figure import Figure
    _set = Text.set_text
    def set_text(self, s):
        return _set(self, tr(s) if isinstance(s, str) else s)
    Text.set_text = set_text
    _save = Figure.savefig
    def savefig(self, fname, *a, **k):
        if isinstance(fname, str): fname = fname.replace('report_zh/', 'report_en/').replace('outputs/report_figs/', 'report_en/figures/')
        os.makedirs(os.path.dirname(fname) or '.', exist_ok=True)
        return _save(self, fname, *a, **k)
    Figure.savefig = savefig
