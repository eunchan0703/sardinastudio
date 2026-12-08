# 홈페이지를 찍어 내는 도구.
#
# 게임이 다섯이고 언어가 둘이라 손으로 쓰면 스무 장이 넘는다 — 머리말·메뉴·바닥글이
# 장마다 흩어지면 게임을 하나 늘릴 때마다 그만큼 고쳐야 하고, 반드시 어긋난다.
# 그래서 «게임 표» 한 곳만 고치고 이 파일을 돌린다.
#
#   python3 _gen.py && python3 _check.py
#
# 찍는 것 (전부 한/영 짝, 이름은 옛 주소 그대로 — 플레이 콘솔이 이 주소들을 물고 있다):
#   index · <게임>.html · support · delete-account · privacy · terms(이 둘은 본문이 손글, 껍데기만)
#   + 404.html · sitemap.xml
#
# 스크린샷은 우리가 담지 않고 Play 스토어 CDN 을 그대로 가리킨다 — 저장소도
# 페이지 트래픽도 늘지 않는다. 주소는 스토어 페이지의 «스크린샷 이미지» img
# 에서 뽑았다(shots 값).
#
# 2026-10 5차 시안 — 첫 화면은 «회사»(로고 · 슬로건 · 소개 한 줄 · 단추), 그 아래 GAMES 카드 ·
# 스튜디오 · 바닥글. 밝은 바탕. 그림은 «우리 게임의 실제 그림» 만 쓴다 — Play 스토어 스크린샷 · 앱 아이콘 · 로고.
# 사장님 지시(2026-10-13): «거짓 이미지 생성해서는 하지 마. 그냥 우리 게임 그대로 넣으면 됨».
# 근거와 참고 사이트는 _REDESIGN_NOTES.md.

import datetime, hashlib, html, io, json, os, re
from pathlib import Path
import shutil
from urllib.parse import quote

OUT = os.path.dirname(os.path.abspath(__file__))

# 절대 주소 — og:image · hreflang · canonical · sitemap 은 상대 주소를 못 쓴다.
# 도메인을 붙이면 이 두 줄만 바꾼다.
SITE = "https://eunchan0703.github.io/sardinastudio/"
BASE = "/sardinastudio/"
MAIL = "sardina.chans@gmail.com"
# 찍는 날의 해. 손으로 적어 두면 해가 바뀌어도 아무도 안 고친다.
YEAR = datetime.date.today().year


def _hash(name):
    # 정적 파일 주소에 내용 해시를 붙인다. 브라우저·CDN 이 옛 파일을 물고 있어
    # «고쳤는데 화면이 그대로» 가 반복됐다 — 내용이 바뀌면 주소가 바뀌므로
    # 강제 새로고침 없이도 새 것을 받는다.
    return hashlib.md5(io.open(os.path.join(OUT, name), "rb").read()).hexdigest()[:8]


CSS_V = _hash("style.css")
JS_V = _hash("site.js")

# 홈 첫 화면 배너의 색 — "a"(밝은 라벤더 #e0dbff→#c2b9ff) | "b"(가운데 남보라 #c3bbff→#968bf6) | "c"(연하늘 #eef6ff→#d4e7fc).
# style.css 의 .home-hero[data-tone] 과 짝이다. 6차(아주 옅은 라벤더)는 «너무 약함», 7차(진한 남보라)는 «너무 셈»,
# 8차 b 는 «보라 말고 연한 다른 색» — 9차에서 연하늘 c 를 골랐다(화면 비교는 _review/v9/).
HERO_TONE = "c"

# 웹폰트 — Pretendard(OFL) 를 jsDelivr 에서 받는다. 버전을 못박고(1.3.9, 2023-11 배포)
# SRI 로 내용까지 묶는다. «dynamic-subset» 이라 화면에 쓰인 글자 묶음만 받는다.
# ⚠ 2026-08 에는 «외부 폰트 없음(트래픽 최소)» 이 사장님 지시였다(커밋 3571de3).
#   다시 여쭙는 중 — False 로 두면 시스템 폰트(애플 산돌고딕·맑은 고딕)로 돌아가고,
#   다른 곳은 하나도 안 바뀐다. 첫 방문에 약 350~380KB 를 더 받는다(2026-10-13 실측).
WEBFONT = True
FONT_CSS = ("https://cdn.jsdelivr.net/npm/pretendard@1.3.9/dist/web/variable/"
            "pretendardvariable-dynamic-subset.css")
FONT_SRI = "sha384-uR1wgObmx89ZQ4VVXHdzjbDJZ1PvBK01K+E3GebmaBKdZ87qRJvBWPoPbzWeEd5T"

# 첫 화면 가로 스크린샷의 sizes — showcase() 와 미리 받기(preload) 가 같은 값을 써야 같은 파일을 고른다
HERO_WIDE_SIZES = "(max-width: 959px) 92vw, 640px"

# ── 스튜디오 표 — 회사 정보는 여기만 ───────────────────────────────────────
# 비어 있으면 화면에 아예 안 나온다. «준비 중» 같은 빈 자리를 공개 화면에 띄우지 않는다.
# 위치(도시·주소)는 사장님 지시로 사이트 어디에도 안 적는다(2026-10-13).
STUDIO = dict(
    # TODO(사장님): 첫 화면 슬로건은 7차 후보 1번이다(후보 셋은 _REDESIGN_NOTES.md «v7»).
    #   숫자·수상·순위 같은 지어낸 사실은 넣지 않았다.
    #   2번: «SMALL GAMES, BIG SMILES» / «작은 게임, 큰 웃음»
    #   3번: «PLAY FOR CATS AND HUMANS» / «고양이와 사람, 모두의 놀이»
    # 첫 화면: slogan(영어 대문자 큰 제목, 두 언어 공통) → slogan_line(그 언어의 한 줄, 없으면 안 나온다)
    #          → 게임 이름 줄(게임 표에서 저절로, 작게).
    slogan="We make play",
    ko=dict(
        slogan_line="우리는 놀이를 만듭니다",
        about=("Sardina Studio 는 모바일 게임을 만드는 스튜디오입니다. 고양이를 위한 게임부터 "
               "워드 퍼즐, 레트로 감성의 아케이드까지 — 지금은 Android 용 게임을 Google Play 에 "
               "내고 있습니다."),
    ),
    en=dict(
        slogan_line=None,   # 영어 쪽은 큰 제목이 곧 그 말이다
        about=("Sardina Studio is a mobile game studio. From games made for cats to word "
               "puzzles and retro arcade — our games are on Google Play for Android."),
    ),
    ja=dict(
        slogan_line="私たちは「遊び」をつくります",
        about=("Sardina Studio はモバイルゲームをつくるスタジオです。ネコのためのゲームから"
               "ワードパズル、レトロなアーケードまで — いまは Android 向けのゲームを "
               "Google Play で配信しています。"),
    ),
    # TODO(사장님): SNS 가 생기면 (이름, 주소) 로 넣는다. 예: ("YouTube", "https://…")
    sns=[],
    # TODO(사장님): 사업자 정보. (한국어 이름, 영어 이름, 값) — 값이 None 인 줄은 안 나온다.
    #   «주소» 칸은 위치를 안 적기로 해서 뺐다. 법적으로 적어야 하면 그때 줄을 더한다.
    biz=[
        ("상호", "Company", None),
        ("대표자", "CEO", None),
        ("사업자등록번호", "Business registration no.", None),
        ("통신판매업 신고번호", "Mail-order business no.", None),
    ],
)

# ── 게임 표 — 여기만 고친다 ─────────────────────────────────────────────
# 한 줄 = 회사 첫 화면 그림 모음 · 홈 카드 · 게임 쪽 · 다른 게임 줄 · 고객지원 선택칸 · 사이트맵.
# hero — 맨 앞으로 내세울 «실제 스크린샷 주소»(게임 쪽 첫 화면 · 카드 · 회사 첫 화면 그림 모음).
#   shots 안의 주소만 된다(_gen.py 가 확인한다).
#   비어 있으면(None) shots 의 순서 그대로. 그림은 표의 칸으로만 가른다(이름으로 안 가른다 — showcase()):
#     가로 스크린샷(shot_wide) → 한 장을 원래 비율 그대로 크게
#     세로 스크린샷           → 2~3장을 원래 비율 그대로 나란히(폰 화면 모양 둥근 모서리만)
#     스크린샷 없음           → 앱 아이콘(게임 색 옅은 판 위)
#   새로 그린 그림·합성 장면은 넣지 않는다.
# shot_wide — 스크린샷이 가로면 True, 세로면 False. CDN 에서 받아 잰 실제 크기(2026-10-13):
#   냥방망이 2540×1440 · 냥방망이 2 1259×713 · 워드리아 576×1024 · 붐브릭 1080×1920.
#   CDN 은 =w 로 원본보다 크게 달라고 해도 원본 크기에서 멈춘다(늘려 주지 않는다).
# facts — 첫 칸이 카드의 장르 줄이 된다. 게임 쪽 «정보» 목록의 «특징» 줄에도 글자로 쓴다.
GAMES = [
    dict(
        slug="catbat", accent="#e98783", icon="game_cat.png", shot_wide=True,
        hero=None,
        store="https://play.google.com/store/apps/details?id=com.BigSmileMen.Cat",
        platforms=("Android",),
        ko=dict(
            name="냥방망이",
            tagline="집사야, 나도 게임하고 싶다.",
            blurb="사랑스러운 우리 냥이에게도 취미 하나. 화면 위를 도망 다니는 "
                  "장난감을 앞발로 탁 잡는 사이 즐거움과 활력이 따라오고, 덤으로 "
                  "반사 신경까지 단련됩니다. 최고의 집사가 되어 주세요.",
            facts=["캐주얼", "고양이 전용", "전체이용가"],
        ),
        en=dict(
            name="Cat Bat",
            tagline="Hey human — I want to play too.",
            blurb="Give your cat a hobby of their own. A toy darts across the screen, "
                  "a paw comes down: fun, energy, and sharper reflexes in the bargain. "
                  "Be the best human they could ask for.",
            facts=["Casual", "Made for cats", "Everyone"],
        ),
        shots=[
            "https://play-lh.googleusercontent.com/Gx7TE359GExQnS5H4u6v67pArgjYBpCVvtt1KVg1vdBCOazkcX5oZOtWyQk9Ov5Os2sjxfMpw1mk06BpaSid",
            "https://play-lh.googleusercontent.com/kPeURQOfDJtQLodKMdKCePQgV0ItGO9smmbJOLFPQABhHOcR7f2Fcd77ElbDK8elRBBu9-Yvhi_AwuiS-i3I4W0",
            "https://play-lh.googleusercontent.com/LxNz7uhWk_BQt7jjoayAc55Dx3XyoGSOacIXJmx74gbGhSdoRF0Z_G1IiEIVwGabq5nJQfJ9Z85ttos-YfDO",
            "https://play-lh.googleusercontent.com/pzOF79B9WyZNZVJYZNCp9KLge5VU-qtehb1jD1yj7QSXyYKnkqkwK1IgWUJf-g9-rgjNawmcKA28hMisEoeY",
        ],
    ),
    dict(
        slug="catbat2", accent="#f07a2b", icon="game_cat2.png", shot_wide=True,
        hero=None,
        store="https://play.google.com/store/apps/details?id=com.silverchan.catbat2",
        platforms=("Android",),
        ko=dict(
            name="냥방망이 2",
            tagline="집사야, 나도 게임하고 싶다 — 이번엔 3D 로.",
            blurb="우리 냥이의 취미가 입체가 됐습니다. 속이 통째로 3D 라 장난감이 "
                  "다가왔다 멀어지고 옆으로 빠져나갑니다. 앞발이 거리까지 재야 하니 "
                  "더 오래, 더 신나게 놉니다. 최고의 집사가 되어 주세요.",
            facts=["3D", "캐주얼", "고양이 전용"],
        ),
        en=dict(
            name="Cat Bat 2",
            tagline="Hey human — I want to play too. In 3D this time.",
            blurb="Your cat's hobby just gained depth. The whole thing is 3D inside, so "
                  "the toy drifts closer, backs away and slips past the side. A paw now "
                  "has to judge distance too — longer play, more excitement. "
                  "Be the best human they could ask for.",
            facts=["3D", "Casual", "Made for cats"],
        ),
        shots=[
            "https://play-lh.googleusercontent.com/YJLPNsr2TK0SSgSqXtcidsJc2QRHDlheD7D6I9b_HuJuFGlvsZ1cVUoe375aPE39rntO1zmAh-11KWoqkho_7w",
            "https://play-lh.googleusercontent.com/l4pgDHpSVbv0TdZluCAFDNQ6NdJZLEOPSJf211ztCGrVB7ZuSlANyqD8SSXCRjsdjse8VMa6msn1XdPLaPpN",
            "https://play-lh.googleusercontent.com/aq9WO7LbSHxqNTgenOa78LagqA-Avgis7z80Z0-Ve-C-1A-3oCQMxX3cUGZfY_hQZQelvhOF8QbkuEddZDUB",
            "https://play-lh.googleusercontent.com/XbpNNYp-PKuCJwkItvbIGqOSn0496bc6AbB_E6Tg3wkIcWXiPkiI2KYP5LbcV3SNlEriEPggTnK4emTsANCC",
        ],
    ),
    dict(
        slug="wordria", accent="#7c4dbe", icon="game_wordria.png", shot_wide=False,
        hero=None,
        store="https://play.google.com/store/apps/details?id=com.sardinastudio.wordria",
        platforms=("Android",),
        ko=dict(
            name="워드리아",
            tagline="쓸어서 단어를 만들고, 판을 채웁니다.",
            blurb="쉽고 재미있게 당신의 두뇌를 영리하게 만드세요. "
                  "알파벳을 스와이프하여 단어를 조합하면 빈칸이 채워집니다. "
                  "수많은 스테이지와 특별 스테이지, 다양한 보너스까지 전부 무료 — "
                  "인터넷이 없는 곳에서도 그대로 이어집니다.",
            facts=["워드 퍼즐", "오프라인 플레이", "무료"],
        ),
        en=dict(
            name="WORDRIA",
            tagline="Swipe the letters, fill the board.",
            blurb="Swipe across the scattered letters to spell a word and the empty "
                  "squares fill in, one row at a time. An easy, enjoyable way to keep "
                  "your mind sharp — plenty of stages, special stages and bonuses, all "
                  "free, and it keeps going with no internet at all.",
            facts=["Word puzzle", "Plays offline", "Free"],
        ),
        shots=[
            "https://play-lh.googleusercontent.com/mVXFewaU-mYI1fruET46EgMn72q2zeER8GxNQ_0Q3gkrzN7kayuvZE88z2u7kZzC4HR4I1JaOAnadDwwRSR73w",
            "https://play-lh.googleusercontent.com/jdiMQ_Gh4_e3KwuIqtneXYUyAgI2nQTv7EkCP5juzaBEW9l7NgQP160JJKw1koQum2Uybo5WFiYJ5jRwhU7W",
            "https://play-lh.googleusercontent.com/9ufoeybIGzxAVZaw1r5c_bxQDFjcBfjBg_94rP8mni-XPLZYNKAkROcBD0zlPdcegQtRW1lrZxRNUFiQbfjnfU0",
        ],
    ),
    dict(
        slug="boombrick", accent="#3ac6e8", icon="game_boombrick.png", shot_wide=False,
        hero=None,
        store="https://play.google.com/store/apps/details?id=com.BigSmileMen.BlockDestroy",
        platforms=("Android",),
        ko=dict(
            name="붐브릭",
            tagline="우주로 날아간 토끼 «개토» 와 함께 벽돌을 부숩니다.",
            blurb="개토와 함께 우주에 있는 벽돌을 부셔주세요! "
                  "레트로 감성의 그래픽과 시원한 타격감을 느껴보세요. "
                  "높은 점수를 획득해 1등에 도전하세요! "
                  "출퇴근길·등하굣길 심심할 때 시간을 순삭하세요.",
            facts=["아케이드", "벽돌깨기", "레트로 도트"],
        ),
        en=dict(
            name="BoomBrick",
            tagline="Smashing space bricks with Gaeto the rabbit.",
            blurb="Bounce the ball up and take the floating bricks out one by one. "
                  "Retro pixel art, a satisfying pop on every hit, and a high score to "
                  "chase all the way to first place. One run fits neatly into a commute.",
            facts=["Arcade", "Brick breaker", "Retro pixel art"],
        ),
        shots=[
            "https://play-lh.googleusercontent.com/RGjkScrcPV2Z9KipwLjpCfAD9fwIAOT6jiK1hFSpcxI-znz0Dti4Z2Q7WuPE2dPVtH2lvGO-60Q7GHofqc_v4A",
            "https://play-lh.googleusercontent.com/O314RmP7G3M9USJNAY56LJlBHfhnbs-XDdE2KV8CWkl1jjW1lo181ugw61pXixVNhsIo1sxWqScNKcKUQf5u4cE",
            "https://play-lh.googleusercontent.com/XtbfI8MMRWAjYN0wFoMK13IW4fJ7X25SobHDu3g4ELU8PmCuoymbVhllPFHXThkvk_8lBXcUnxa3OYxZHEb40w",
        ],
    ),
    dict(
        slug="spacesmasher", accent="#6d5cf0", icon="game_spacesmasher.png", shot_wide=False,
        hero=None,
        store="https://play.google.com/store/apps/details?id=com.sardinastudio.spacesmasher",
        platforms=("Android",),
        ko=dict(
            name="우주뿌셔",
            tagline="좌우로 두드려 행성을 부수는 캐주얼 아케이드.",
            blurb="좌우를 번갈아 두드려 쏟아지는 낙석을 피하고 행성을 부숩니다. "
                  "1:1 대전으로 다른 사람과 같은 판을 동시에 달릴 수도 있습니다.",
            facts=["캐주얼 아케이드", "1:1 대전"],
        ),
        en=dict(
            name="Space Smasher",
            tagline="Tap left and right to smash planets.",
            blurb="Alternate taps to dodge the falling rocks and break the planets. "
                  "A 1v1 mode lets you run the very same board against someone else.",
            facts=["Casual arcade", "1v1 versus"],
        ),
        shots=[],
    ),
]

# 일본어 칸 — 위 표의 게임마다 한 줄. 이 다섯은 스토어에 일본어 등록정보가 없어 이름은 영어 이름 그대로 쓴다.
GAMES_JA = dict(
    catbat=dict(
        name="Cat Bat",
        tagline="ねえ飼い主、ぼくもゲームしたい。",
        blurb="かわいいうちのネコにも趣味をひとつ。画面を逃げ回るおもちゃを前足でパシッと"
              "つかまえるうちに、楽しさと元気がついてきて、おまけに反射神経まで鍛えられます。"
              "最高の飼い主になってあげてください。",
        facts=["カジュアル", "ネコ専用", "全年齢"],
    ),
    catbat2=dict(
        name="Cat Bat 2",
        tagline="ねえ飼い主、ぼくもゲームしたい — 今度は3Dで。",
        blurb="うちのネコの趣味が立体になりました。中身がまるごと3Dなので、おもちゃが"
              "近づいては離れ、横へすり抜けていきます。前足で距離まで測らないといけないから、"
              "もっと長く、もっと夢中で遊べます。最高の飼い主になってあげてください。",
        facts=["3D", "カジュアル", "ネコ専用"],
    ),
    wordria=dict(
        name="WORDRIA",
        tagline="なぞって単語をつくり、マスを埋めよう。",
        blurb="楽しく手軽に頭の体操。アルファベットをスワイプして英単語をつくると、"
              "空いたマスが埋まっていきます。たくさんのステージにスペシャルステージ、"
              "いろいろなボーナスまですべて無料 — インターネットがない場所でもそのまま遊べます。",
        facts=["ワードパズル", "オフラインプレイ", "無料"],
    ),
    boombrick=dict(
        name="BoomBrick",
        tagline="宇宙へ飛び出したウサギ「ゲト」と一緒にブロックを壊そう。",
        blurb="ゲトと一緒に宇宙に浮かぶブロックを壊そう！レトロなドット絵と爽快な手ごたえ。"
              "ハイスコアを出して1位を目指そう。通勤・通学のちょっとした時間にぴったりです。",
        facts=["アーケード", "ブロック崩し", "レトロドット"],
    ),
    spacesmasher=dict(
        name="Space Smasher",
        tagline="左右にタップして惑星を壊すカジュアルアーケード。",
        blurb="左右を交互にタップして、降ってくる岩をよけながら惑星を壊します。"
              "1対1の対戦では、ほかのプレイヤーと同じ盤面を同時に走ることもできます。",
        facts=["カジュアルアーケード", "1対1対戦"],
    ),
)
for _g in GAMES:
    _g["ja"] = GAMES_JA[_g["slug"]]

# 찍는 언어 — 한 줄 늘리면 장 · 언어 단추 · hreflang · 사이트맵이 같이 는다(STR · STUDIO · 게임 표에 그 언어 칸이 있어야 한다).
LANGS = ("ko", "en", "ja")

# _games 원본은 GitHub Pages 대상 밖에 두고, 공개할 때만 페이지와 그림을 찍는다.
GAME_PACKS = [json.loads(p.read_text(encoding="utf-8"))
              for p in sorted((Path(OUT) / "_games").glob("*/game.json"))]
GAMES = [g for g in GAME_PACKS if g["published"]] + GAMES


def sync_game_pack(g):
    slug = g["slug"]
    source = Path(OUT) / "_games" / slug / "media"
    target = Path(OUT) / "assets" / slug
    if g["published"]:
        shutil.copytree(source, target, dirs_exist_ok=True)
        return
    for lang in LANGS:
        (Path(OUT) / page_name(slug, lang)).unlink(missing_ok=True)
    if target.is_dir():
        for item in source.iterdir():
            (target / item.name).unlink(missing_ok=True)
        if not any(target.iterdir()):
            target.rmdir()


# ── 문구 표 ─────────────────────────────────────────────────────────────
# topics — 메일 틀. 게임 쪽 «버그 신고» 링크와 고객지원의 메일 쓰기가 같은 틀을 쓴다
#   (JS 에도 이 표를 JSON 으로 넘긴다 — 두 벌로 적으면 어긋난다). {game} 에 게임 이름.
#   계정 삭제 틀은 delete-account 장이 묻는 것(게임 이름 · 로그인 구글 계정)과 같은 것을
#   묻는다 — 둘이 다르면 사용자가 어느 쪽을 따라야 할지 모른다.
STR = dict(
    ko=dict(
        lang="ko", skip="본문 바로가기", nav_label="주 메뉴", lang_label="언어 선택",
        home="홈", games="게임", studio="스튜디오", support="고객지원",
        privacy="개인정보처리방침", terms="이용약관", delete="계정 삭제", faq="자주 묻는 질문",
        foot_nav="바닥글 메뉴",
        store="Google Play", store_long="Google Play에서 다운로드",
        see_games="게임 보기",
        games_sub="Google Play 에서 만날 수 있는 게임",
        about_h="ABOUT US", contact_btn="문의하기",
        shots="스크린샷", prev="이전 스크린샷", next="다음 스크린샷",
        shot_alt="{name} 스크린샷 {i}/{n}", about_game="게임 소개", info="정보",
        i_dev="개발", i_platform="플랫폼", i_features="특징", i_download="다운로드",
        i_privacy="개인정보",
        help="도움이 필요하세요?", h_bug="버그 신고", h_other="문의 메일",
        more_games="다른 게임",
        s_title="고객지원", s_h1="무엇을 도와드릴까요?",
        s_lede="먼저 자주 묻는 질문을 확인해 주세요. 해결되지 않으면 메일로 알려 주세요.",
        c_h="메일 문의",
        c_p="게임과 문의 종류를 고르면 제목과 적을 내용이 채워진 메일 쓰기 화면이 열립니다.",
        c_game="게임", c_none="고르지 않음", c_topic="문의 종류", c_btn="메일 쓰기",
        c_subject="제목", c_copy="주소 복사", c_copied="주소를 복사했습니다.",
        c_copy_fail="복사하지 못했습니다. 주소를 직접 선택해 주세요.",
        c_note="PC 에서는 Gmail 쓰기 화면이, 폰에서는 메일 앱이 열립니다. 열리지 않으면 위 주소로 직접 보내 주세요.",
        nf_title="페이지를 찾을 수 없습니다", nf_p="주소가 바뀌었거나 없는 페이지입니다.",
        topics=dict(
            bug=("버그 신고",
                 "게임: {game}\n기기 모델: \nAndroid 버전: \n앱 버전: \n"
                 "언제, 무엇을 하다가 생겼나요: \n\n(스크린샷이나 화면 녹화가 있으면 첨부해 주세요)"),
            payment=("결제·환불 문의",
                     "게임: {game}\nGoogle Play 주문 번호: \n구매한 날짜와 시각: \n상품: \n내용: "),
            restore=("데이터 복구 문의",
                     "게임: {game}\n기기 모델: \n구글 계정 연결 여부: \n상황: "),
            delete=("계정 삭제 요청",
                    "게임: {game}\n로그인에 쓰신 구글 계정 주소: \n\n"
                    "(본인 확인을 위해 로그인에 쓰신 구글 계정으로 보내 주세요)"),
            other=("기타 문의", "게임: {game}\n내용: "),
        ),
    ),
    en=dict(
        lang="en", skip="Skip to content", nav_label="Main menu", lang_label="Language",
        home="Home", games="Games", studio="Studio", support="Support",
        privacy="Privacy Policy", terms="Terms of Service", delete="Delete account", faq="FAQ",
        foot_nav="Footer menu",
        store="Google Play", store_long="Get it on Google Play",
        see_games="See our games",
        games_sub="Our games on Google Play",
        about_h="ABOUT US", contact_btn="Contact us",
        shots="Screenshots", prev="Previous screenshot", next="Next screenshot",
        shot_alt="{name} screenshot {i} of {n}", about_game="About the game", info="Info",
        i_dev="Developer", i_platform="Platform", i_features="Features",
        i_download="Download", i_privacy="Privacy",
        help="Need a hand?", h_bug="Report a bug", h_other="Email us",
        more_games="More games",
        s_title="Support", s_h1="How can we help?",
        s_lede="Please check the FAQ first. If it does not answer your question, email us.",
        c_h="Email us",
        c_p="Pick the game and the topic, and a new email opens with the subject and "
            "the details we need already filled in.",
        c_game="Game", c_none="Not selected", c_topic="Topic", c_btn="Write email",
        c_subject="Subject", c_copy="Copy address", c_copied="Address copied.",
        c_copy_fail="Could not copy. Please select the address manually.",
        c_note="On a computer this opens Gmail; on a phone, your mail app. If nothing opens, send your message to the address above.",
        nf_title="Page not found", nf_p="The address may have changed, or the page does not exist.",
        topics=dict(
            bug=("Bug report",
                 "Game: {game}\nDevice model: \nAndroid version: \nApp version: \n"
                 "What happened, and when: \n\n(Screenshots or a screen recording help a lot.)"),
            payment=("Payment or refund",
                     "Game: {game}\nGoogle Play order number: \nDate and time of purchase: \n"
                     "Item: \nDetails: "),
            restore=("Data recovery",
                     "Game: {game}\nDevice model: \nGoogle account linked (yes/no): \n"
                     "What happened: "),
            delete=("Account deletion request",
                    "Game: {game}\nGoogle account you signed in with: \n\n"
                    "(To verify it is you, please send this from that same Google account.)"),
            other=("Other question", "Game: {game}\nMessage: "),
        ),
    ),
)

STR["ja"] = dict(
    lang="ja", skip="本文へ移動", nav_label="メインメニュー", lang_label="言語",
    home="ホーム", games="ゲーム", studio="スタジオ", support="サポート",
    privacy="プライバシーポリシー", terms="利用規約", delete="アカウント削除", faq="よくある質問",
    foot_nav="フッターメニュー",
    store="Google Play", store_long="Google Play でダウンロード",
    see_games="ゲームを見る",
    games_sub="Google Play で遊べるゲーム",
    about_h="ABOUT US", contact_btn="お問い合わせ",
    shots="スクリーンショット", prev="前のスクリーンショット", next="次のスクリーンショット",
    shot_alt="{name} スクリーンショット {i}/{n}", about_game="ゲーム紹介", info="情報",
    i_dev="開発", i_platform="プラットフォーム", i_features="特徴", i_download="ダウンロード",
    i_privacy="個人情報",
    help="お困りですか？", h_bug="不具合の報告", h_other="メールで問い合わせ",
    more_games="ほかのゲーム",
    s_title="サポート", s_h1="どのようなご用件でしょうか？",
    s_lede="まずは「よくある質問」をご確認ください。解決しない場合はメールでお知らせください。",
    c_h="メールでのお問い合わせ",
    c_p="ゲームとお問い合わせの種類を選ぶと、件名と必要な項目が入ったメール作成画面が開きます。",
    c_game="ゲーム", c_none="選択しない", c_topic="お問い合わせの種類", c_btn="メールを書く",
    c_subject="件名", c_copy="アドレスをコピー", c_copied="アドレスをコピーしました。",
    c_copy_fail="コピーできませんでした。アドレスを直接選択してください。",
    c_note="パソコンでは Gmail が、スマートフォンではメールアプリが開きます。何も開かない場合は、上のアドレス宛てに直接お送りください。",
    nf_title="ページが見つかりません", nf_p="アドレスが変わったか、ページが存在しません。",
    topics=dict(
        bug=("不具合の報告",
             "ゲーム: {game}\n端末の機種名: \nAndroid のバージョン: \nアプリのバージョン: \n"
             "いつ、何をしているときに起きたか: \n\n(スクリーンショットや画面録画があると助かります。)"),
        payment=("お支払い・返金",
                 "ゲーム: {game}\nGoogle Play の注文番号: \n購入した日時: \n"
                 "購入したアイテム: \n内容: "),
        restore=("データの復旧",
                 "ゲーム: {game}\n端末の機種名: \nGoogle アカウントの連携(あり/なし): \n"
                 "状況: "),
        delete=("アカウント削除の依頼",
                "ゲーム: {game}\nログインに使った Google アカウント: \n\n"
                "(ご本人確認のため、その Google アカウントからお送りください。)"),
        other=("その他のお問い合わせ", "ゲーム: {game}\n内容: "),
    ),
)
LOCALE = dict(ko="ko_KR", en="en_US", ja="ja_JP")
LANG_NAME = dict(ko="한국어", en="English", ja="日本語")

# Google Play 고객센터 «Google Play에서 환불 요청하기» — 환불 안내의 1차 근거
# (2026-10-13 확인: 구매 후 48시간이 지난 항목은 개발자에게 문의하라고 안내한다).
# 우리 정책이 아니라 구글 정책이라 우리 말로 옮겨 적지 않고 링크로 넘긴다.
REFUND_URL = dict(ko="https://support.google.com/googleplay/answer/15574897?hl=ko",
                  en="https://support.google.com/googleplay/answer/15574897?hl=en",
                  ja="https://support.google.com/googleplay/answer/15574897?hl=ja")


# ── 도움 함수 ───────────────────────────────────────────────────────────
def esc(s):
    return html.escape(s, quote=True)


def page_name(slug, lang):
    return f"{slug}.html" if lang == "ko" else f"{slug}-{lang}.html"


def variants(path):
    """한 장의 언어별 파일 — 언어 단추 · hreflang · 사이트맵이 같이 쓴다."""
    if path.startswith("index") or path == "./":
        return {l: home_href(l) for l in LANGS}
    base = re.sub(r"-(en|ja)\.html$", ".html", path)[:-5]
    return {l: page_name(base, l) for l in LANGS}


def other(lang):
    return "en" if lang == "ko" else "ko"


def home_href(lang):
    # 한국어 홈은 «./» — 옛 장들이 쓰던 주소 그대로
    return "./" if lang == "ko" else f"index-{lang}.html"


def index_href(lang):
    return "index.html" if lang == "ko" else f"index-{lang}.html"


def abs_url(path):
    return SITE if path in ("index.html", "./") else SITE + path


def mailto(subject, body=""):
    # RFC 6068 — 줄바꿈은 %0D%0A. & 는 HTML 속성 안이라 &amp; 로 쓴다.
    q = "subject=" + quote(subject, safe="")
    if body:
        q += "&amp;body=" + quote(body.replace("\n", "\r\n"), safe="")
    return f"mailto:{MAIL}?{q}"


def topic_mail(lang, topic, game_name=""):
    label, body = STR[lang]["topics"][topic]
    prefix = f"[{game_name}] " if game_name else "[Sardina Studio] "
    return mailto(prefix + label, body.format(game=game_name))


def icon(name, size=20, cls="i"):
    return (f'<svg class="{cls}" width="{size}" height="{size}" aria-hidden="true" '
            f'focusable="false"><use href="#i-{name}"/></svg>')


# 아이콘은 꼭 필요한 것만 — 화살표 둘, 바깥 링크, 복사, 언어 고르기(지구 · 아래 꺾쇠).
SPRITE = """<svg width="0" height="0" style="position:absolute" aria-hidden="true">
  <defs>
    <symbol id="i-left" viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></symbol>
    <symbol id="i-right" viewBox="0 0 24 24"><path d="M9 5l7 7-7 7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></symbol>
    <symbol id="i-ext" viewBox="0 0 24 24"><path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></symbol>
    <symbol id="i-globe" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.6 3.8 5.6 3.8 9s-1.3 6.4-3.8 9c-2.5-2.6-3.8-5.6-3.8-9S9.5 5.6 12 3z"/></g></symbol>
    <symbol id="i-down" viewBox="0 0 24 24"><path d="M6 9l6 6 6-6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></symbol>
    <symbol id="i-copy" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="8.5" y="8.5" width="11.5" height="11.5" rx="2"/><path d="M15.5 8.5V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v9.5a1 1 0 0 0 1 1h3.5"/></g></symbol>
  </defs>
</svg>"""


# ── 게임 그림 — 우리 게임의 실제 그림만 ───────────────────────────────────
# 회사 첫 화면의 그림 모음 · 게임 쪽 첫 화면 · GAMES 카드가 같은 규칙을 쓴다. 자르지도(cover) 늘리지도 않는다:
# width/height 를 실제 비율(가로 540×306 · 세로 540×960 — CDN 원본을 잰 값과 같은 비율)로 주고
# 높이는 auto 로 둔다.


def featured(g):
    """맨 앞에 놓을 실제 스크린샷 순서 — hero 칸이 있으면 그 주소를 맨 앞으로."""
    shots = list(g["shots"])
    if g.get("hero"):
        shots.remove(g["hero"])
        shots.insert(0, g["hero"])
    return shots


def showcase(g, lang, where):
    """where — "hero"(게임 쪽 첫 화면 오른쪽) | "card"(GAMES 카드의 옅은 판 안)."""
    t = g[lang]
    load = "" if where == "hero" else ' loading="lazy"'
    if t.get("cover"):
        return (f'<div class="game-cover"><img src="assets/{g["slug"]}/{t["cover"]}" '
                f'alt="{esc(t["cover_alt"])}" width="1024" height="500"{load}></div>')
    shots = featured(g)
    n = len(shots)
    if shots and g["shot_wide"]:
        u = shots[0]
        ss = ", ".join(f"{u}=w{c}-rj {c}w" for c in (540, 800, 1080, 1440, 1920))
        sizes = (HERO_WIDE_SIZES if where == "hero"
                 else "(max-width: 639px) 84vw, (max-width: 959px) 42vw, 34vw")
        alt = STR[lang]["shot_alt"].format(name=t["name"], i=1, n=n)
        return (f'<div class="show show-wide"><img class="shot" src="{u}=w1080-rj" srcset="{ss}" '
                f'sizes="{sizes}" alt="{esc(alt)}" width="540" height="306"{load} decoding="async"></div>')
    if shots:
        k = min(n, 3)
        sizes = ("(max-width: 639px) 27vw, (max-width: 959px) 22vw, 210px" if where == "hero"
                 else "(max-width: 639px) 24vw, 130px")
        imgs = "".join(
            f'<img class="shot" src="{u}=w540-rj" '
            f'srcset="{u}=w270-rj 270w, {u}=w400-rj 400w, {u}=w540-rj 540w, {u}=w720-rj 720w" '
            f'sizes="{sizes}" alt="{esc(STR[lang]["shot_alt"].format(name=t["name"], i=i + 1, n=n))}" '
            f'width="540" height="960"{load} decoding="async">'
            for i, u in enumerate(shots[:k]))
        return f'<div class="show show-tall n{k}">{imgs}</div>'
    # 스크린샷이 없는 게임 — 앱 아이콘만(새 그림을 만들어 채우지 않는다)
    return (f'<div class="show show-icon"><img class="big-icon" src="assets/{g["icon"]}" alt="" '
            f'width="160" height="160"{load}></div>')


def collage(cols=3):
    """회사 첫 화면의 그림 모음 — 게임마다 실제 그림 한 장(가로·세로 스크린샷 첫 장, 없으면 아이콘).
    원래 비율 그대로(자르지 않는다) 세 단에 나눠 쌓는데, 높은 그림부터 «지금 가장 낮은 단» 에
    넣어 단 높이를 맞춘다 — 표 순서대로 흘리면 한 단만 길게 늘어졌다(4차 시안 화면에서 확인).
    꾸밈 그림이라 읽기 프로그램에는 숨긴다 — 같은 게임이 바로 아래 GAMES 에 이름과 함께 나온다."""
    items = []
    for g in GAMES:
        shots = featured(g)
        if shots and g["shot_wide"]:
            u = shots[0]
            items.append((306 / 540, f'<img src="{u}=w540-rj" srcset="{u}=w400-rj 400w, {u}=w540-rj 540w, '
                          f'{u}=w800-rj 800w" sizes="(max-width: 959px) 30vw, 210px" alt="" width="540" '
                          f'height="306" class="c-wide">'))
        elif shots:
            u = shots[0]
            items.append((960 / 540, f'<img src="{u}=w400-rj" srcset="{u}=w270-rj 270w, {u}=w400-rj 400w, '
                          f'{u}=w540-rj 540w" sizes="(max-width: 959px) 30vw, 210px" alt="" width="540" '
                          f'height="960" class="c-tall">'))
        else:
            items.append((1.0, f'<img src="assets/{g["icon"]}" alt="" width="160" height="160" class="c-icon">'))
    heights, columns = [0.0] * cols, [[] for _ in range(cols)]
    for h, tag in sorted(items, key=lambda x: -x[0]):   # sorted 은 같은 높이끼리 표 순서를 지킨다
        k = heights.index(min(heights))
        heights[k] += h
        columns[k].append(tag)
    return ('<div class="collage" aria-hidden="true">'
            + "".join(f'<div class="c-col">{"".join(c)}</div>' for c in columns) + "</div>")


# ── 껍데기 ───────────────────────────────────────────────────────────────
def head(lang, title, desc, path, alt_path, noindex=False, preload=None):
    """path / alt_path — 이 장과 짝 장의 파일 이름. hreflang 로 서로를 가리킨다."""
    lines = ['<meta charset="utf-8">',
             '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">',
             f"<title>{esc(title)}</title>",
             f'<meta name="description" content="{esc(desc)}">']
    if noindex:
        lines.append('<meta name="robots" content="noindex">')
    lines += ['<meta name="theme-color" content="#0d0d14">',
              '<meta name="color-scheme" content="dark">']
    if not noindex:
        lines.append(f'<link rel="canonical" href="{abs_url(path)}">')
    hrefs = variants(path) if alt_path else {}
    if alt_path:
        lines += [f'<link rel="alternate" hreflang="{l}" href="{abs_url(h)}">' for l, h in hrefs.items()]
        lines.append(f'<link rel="alternate" hreflang="x-default" href="{abs_url(hrefs["ko"])}">')
    alt_locales = [LOCALE[l] for l in (hrefs or dict.fromkeys(LANGS)) if l != lang]
    # og:image 하나를 모든 장이 같이 쓴다 — 카카오톡·메신저 미리보기용.
    lines += ['<meta property="og:type" content="website">',
              '<meta property="og:site_name" content="Sardina Studio">',
              f'<meta property="og:title" content="{esc(title)}">',
              f'<meta property="og:description" content="{esc(desc)}">',
              f'<meta property="og:url" content="{abs_url(path)}">',
              f'<meta property="og:image" content="{SITE}assets/og.jpg">',
              '<meta property="og:image:width" content="1200">',
              '<meta property="og:image:height" content="630">',
              '<meta property="og:image:alt" content="Sardina Studio">',
              f'<meta property="og:locale" content="{LOCALE[lang]}">',
              *[f'<meta property="og:locale:alternate" content="{l}">' for l in alt_locales],
              '<meta name="twitter:card" content="summary_large_image">',
              '<link rel="icon" href="assets/favicon-32.png" sizes="32x32" type="image/png">',
              '<link rel="apple-touch-icon" href="assets/apple-touch-icon.png">']
    if WEBFONT:
        lines += ['<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>',
                  f'<link rel="stylesheet" href="{FONT_CSS}" integrity="{FONT_SRI}" crossorigin>']
    if preload:
        # 첫 화면 그림 — 가장 먼저 보이는 큰 그림이라 다른 것보다 먼저 받게 한다
        lines.append(preload)
    # «js» 표시를 그리기 전에 단다 — 안 그러면 JS 없을 때용 화면이 한 번 번쩍인다.
    lines += [f'<link rel="stylesheet" href="style.css?v={CSS_V}">',
              "<script>document.documentElement.className='js'</script>",
              f'<script src="site.js?v={JS_V}" defer></script>']
    for g in GAMES:
        if g.get("stylesheet") and path in (index_href(lang), page_name(g["slug"], lang)):
            css = f'assets/{g["slug"]}/{g["stylesheet"]}'
            lines.append(f'<link rel="stylesheet" href="{css}?v={_hash(css)}">')
    return "<head>\n" + "\n".join(lines) + "\n</head>"


def lang_switch(lang, hrefs, up=False):
    # 단추 하나(지금 언어)를 누르면 언어 목록이 열린다 — <details> 라 JS 없이도 열리고 닫힌다.
    # 목록은 지금 장의 짝으로 바로 간다 — 홈으로 튕기면 방침을 읽던 사람이 길을 잃는다.
    # up — 바닥글은 아래 공간이 없어 위로 연다.
    cur = ' aria-current="true"'
    links = "".join(f'<a href="{h}" hreflang="{l}" lang="{l}"{cur if l == lang else ""}>{LANG_NAME[l]}</a>'
                    for l, h in hrefs.items())
    label = STR[lang]["lang_label"]
    up_attr = " data-up" if up else ""
    return (f'<details class="lang-pick"{up_attr}>'
            f'<summary aria-label="{label}: {LANG_NAME[lang]}">{icon("globe", 16)}'
            f'<span class="lp-full">{LANG_NAME[lang]}</span><span class="lp-code">{lang.upper()}</span>'
            f'{icon("down", 14, "i lp-caret")}</summary>'
            f'<div class="lang" role="group" aria-label="{label}">{links}</div></details>')


def header(lang, here, hrefs):
    # 메뉴는 셋(게임 · 스튜디오 · 고객지원). 좁은 화면에서도 한 줄에 들어가므로 햄버거가 없다.
    # 첫 화면 위에서는 투명했다가, 내려가면 흰 단색 띠가 된다(site.js · style.css). 글자는 늘 진한 색이다.
    s = STR[lang]
    g_cur = ' class="is-here"' if here in [g["slug"] for g in GAMES] else ""
    sup_cur = ' aria-current="page"' if here == "support" else ""
    return f"""<header class="site-header" data-header>
  <div class="bar">
    <a class="brand" href="{home_href(lang)}">
      <img src="assets/logo_ink.png" alt="" width="44" height="36">
      <span class="brand-name">Sardina Studio</span>
    </a>
    <nav class="nav" aria-label="{s['nav_label']}">
      <a href="{index_href(lang)}#games"{g_cur}>{s['games']}</a>
      <a href="{index_href(lang)}#studio">{s['studio']}</a>
      <a href="{page_name('support', lang)}"{sup_cur}>{s['support']}</a>
    </nav>
    {lang_switch(lang, hrefs)}
  </div>
</header>"""


def footer(lang, hrefs):
    s = STR[lang]
    sns = "".join(f'<a href="{esc(u)}" rel="noopener">{esc(n)}</a>' for n, u in STUDIO["sns"])
    biz = [(ko if lang == "ko" else en, v) for ko, en, v in STUDIO["biz"] if v]   # 일본어는 영어 이름을 쓴다
    biz_html = ""
    if biz:
        biz_html = ('\n    <p class="ft-biz">' + " · ".join(
            f"{esc(k)} {esc(v)}" for k, v in biz) + "</p>")
    # 계정 삭제는 바닥글에 둔다 — 구글이 «눈에 띄고 찾기 쉬울 것» 을 요구한다
    # (`delete_page` 머리말). 모든 장에 깔리는 자리가 여기다.
    # 개인정보처리방침은 굵게 — 국내 사이트 관행이고, 찾는 사람이 바로 본다.
    return f"""<footer class="site-footer">
  <div class="ft">
    <div class="ft-top">
      <a class="brand" href="{home_href(lang)}"><img src="assets/logo_ink.png" alt="" width="44" height="36" loading="lazy"><span>Sardina Studio</span></a>
      {lang_switch(lang, hrefs, up=True)}
    </div>
    <nav class="ft-links" aria-label="{s['foot_nav']}">
      <a href="{page_name('support', lang)}">{s['support']}</a>
      <a href="{page_name('terms', lang)}">{s['terms']}</a>
      <a class="ft-strong" href="{page_name('privacy', lang)}">{s['privacy']}</a>
      <a href="{page_name('delete-account', lang)}">{s['delete']}</a>{sns}
    </nav>
    <p class="ft-mail"><a href="mailto:{MAIL}">{MAIL}</a></p>{biz_html}
    <p class="ft-copy">© {YEAR} Sardina Studio. All rights reserved.</p>
  </div>
</footer>"""


def shell(lang, *, title, desc, path, alt, body, here=None, body_class="", noindex=False,
          preload=None):
    s = STR[lang]
    # 짝이 없는 장(404)은 언어 단추가 각 언어의 홈으로 간다
    hrefs = variants("index.html") if alt is None else variants(path)
    if 'id="main"' not in body:
        # 손글 본문(<main class="page">)은 건드리지 않으므로 건너뛰기 표적을 앞에 둔다
        body = '<div id="main" tabindex="-1"></div>\n' + body
    return f"""<!DOCTYPE html>
<html lang="{s['lang']}" class="no-js">
{head(lang, title, desc, path, alt, noindex=noindex, preload=preload)}
<body class="{body_class}">
<a class="skip" href="#main">{s['skip']}</a>
{SPRITE}

{header(lang, here, hrefs)}

{body}

{footer(lang, hrefs)}
</body>
</html>
"""


def preload_for(g):
    # 첫 화면의 첫 그림을 미리 받는다 — 가로 스크린샷 한 장만(세로는 작은 그림 여럿이라 필요 없다)
    shots = featured(g)
    if shots and g["shot_wide"]:
        u = shots[0]
        ss = ", ".join(f"{u}=w{c}-rj {c}w" for c in (540, 800, 1080, 1440, 1920))
        # 넓은 화면만 — 폰에서는 미리 받기 판단과 실제 그림 고르기가 어긋나 같은 그림을 두 번 받았다
        # (크롬 경고 «preloaded but not used» 로 확인)
        return (f'<link rel="preload" as="image" href="{u}=w1080-rj" imagesrcset="{ss}" '
                f'imagesizes="{HERO_WIDE_SIZES}" media="(min-width: 960px)">')
    return None


def store_link(g, lang, cls, label=None):
    if not g["store"]:
        return ""
    s = STR[lang]
    # 구글 공식 배지 그림을 흉내 내지 않는다(배지는 고쳐 쓰지 말라는 지침) — 글자 단추.
    return (f'<a class="{cls}" href="{g["store"]}" rel="noopener">{label or s["store"]}'
            f'<span class="sr-only"> — {esc(g[lang]["name"])}</span></a>')


# ── 홈 ───────────────────────────────────────────────────────────────────
# 위에서 아래로: 회사 첫 화면(로고 · 슬로건 · 소개 한 줄 · 단추 · 실제 그림 모음) → GAMES 카드 → 스튜디오 띠.
# 사장님(2026-10-13): «홈페이지에 보통 첫 화면에 회사가 들어가 있지 않아?» — 게임 한 개가
# 첫 화면을 차지하던 4차의 슬라이드를 걷고 회사를 주인공으로 둔다(데브시스터즈·슈퍼센트처럼).
def card_rows(n):
    """카드 수 → 데스크톱 줄마다 몇 장인가. 빈 칸이 안 남게 2장 줄과 3장 줄을 섞는다.
    5 → [2, 3] · 4 → [2, 2] · 6 → [3, 3] · 7 → [2, 2, 3] — 큰 줄(2장)을 앞에 둔다."""
    if n <= 3:
        return [n]
    twos = {0: 0, 1: 2, 2: 1}[n % 3]
    return [2] * twos + [3] * ((n - 2 * twos) // 3)


def index_page(lang):
    s = STR[lang]
    st = STUDIO[lang]
    n = len(GAMES)
    rows = card_rows(n)
    spans = [6 // r for r in rows for _ in range(r)]
    cards = []
    for i, g in enumerate(GAMES):
        t = g[lang]
        wide_t = " wide-t" if n % 2 == 1 and i == 0 else ""   # 태블릿 2열에서 홀수면 첫 장을 두 칸으로
        cards.append(f"""      <article class="g-card span-{spans[i]}{wide_t}" style="--c:{g['accent']}">
        <div class="g-card-art">{showcase(g, lang, "card")}</div>
        <div class="g-card-body">
          <img class="g-card-icon" src="assets/{g['icon']}" alt="" width="160" height="160" loading="lazy">
          <div class="g-card-text">
            <h3><a class="g-card-link" href="{page_name(g['slug'], lang)}">{esc(t['name']).replace('：', '：<wbr>')}</a></h3>
            <p>{esc(t['facts'][0])}</p>
          </div>
          {store_link(g, lang, "g-card-store")}
        </div>
      </article>""")

    line = f'\n      <p class="hero-line">{esc(st["slogan_line"])}</p>' if st.get("slogan_line") else ""
    # 게임 이름 줄 — 표에서 저절로 나온다(게임을 늘리면 여기도 는다)
    names = " · ".join(g[lang]["name"] for g in GAMES)
    body = f"""<main id="main">

<section class="home-hero" data-tone="{HERO_TONE}" aria-labelledby="hero-h">
  <div class="container hero-grid">
    <div class="hero-text">
      <h1 id="hero-h" lang="en">{esc(STUDIO['slogan'])}</h1>{line}
      <p class="hero-sub">{esc(names)}</p>
      <div class="cta">
        <a class="btn btn-primary" href="#games">{s['see_games']}</a>
        <a class="btn btn-ghost" href="{page_name('support', lang)}#contact">{s['contact_btn']}</a>
      </div>
    </div>
    {collage()}
  </div>
</section>

<section class="section" id="games" aria-labelledby="games-h">
  <div class="container">
    <div class="sec-head">
      <h2 class="sec-title" id="games-h" lang="en">GAMES</h2>
      <p class="sec-sub">{s['games_sub']}</p>
    </div>
    <div class="g-grid">
{chr(10).join(cards)}
    </div>
  </div>
</section>

<section class="studio" id="studio" aria-labelledby="studio-h">
  <span id="about"></span><span id="contact"></span>
  <div class="container studio-grid">
    <div>
      <h2 class="studio-title" id="studio-h" lang="en">{s['about_h']}</h2>
      <p class="studio-kicker">{s['studio']}</p>
    </div>
    <div>
      <p class="studio-p">{esc(st['about'])}</p>
      <p><a class="btn btn-primary" href="{page_name('support', lang)}#contact">{s['contact_btn']}</a></p>
    </div>
  </div>
</section>

</main>"""
    desc = {"ko": f"Sardina Studio — {names}. 모바일 게임 스튜디오.",
            "en": f"Sardina Studio — {names}. A mobile game studio.",
            "ja": f"Sardina Studio — {names}。モバイルゲームスタジオ。"}[lang]
    return shell(lang, title="Sardina Studio", desc=desc,
                 path=index_href(lang), alt=index_href(other(lang)), body=body,
                 here="home", body_class="p-home has-hero")


# ── 게임 한 쪽 ───────────────────────────────────────────────────────────
# 첫 화면(왼쪽 글 · 오른쪽 실제 스크린샷) → 소개 → 스크린샷 → 정보 → 도움 → 다른 게임.
def shot_img(g, u, i, n, lang):
    # 스크린샷은 스토어 CDN 에서 곧바로 받는다 (우리 트래픽 0).
    #  · -rj = JPEG. 안 붙이면 PNG 를 주는데 같은 장이 620KB vs 114KB 다
    #    (-rw 는 무손실 WebP 라 오히려 162KB. 이 CDN 에서는 JPEG 가 답이다)
    #  · srcset 으로 화면 크기·배율에 맞는 장만 받는다
    #  · sizes 는 style.css 의 .shot-track img 크기와 짝이다 — 한쪽만 바꾸면 흐려지거나 커진다
    wide = g["shot_wide"]
    w, h = (540, 306) if wide else (540, 960)
    cand = (400, 540, 800, 1080) if wide else (270, 400, 540, 720)
    sizes = "(max-width: 640px) 84vw, 560px" if wide else "(max-width: 640px) 203px, 248px"
    alt = STR[lang]["shot_alt"].format(name=g[lang]["name"], i=i, n=n)
    ss = ", ".join(f"{u}=w{c}-rj {c}w" for c in cand)
    return (f'<img src="{u}=w{cand[1]}-rj" srcset="{ss}" sizes="{sizes}" '
            f'alt="{esc(alt)}" width="{w}" height="{h}" loading="lazy" decoding="async">')


def game_features(g, lang):
    features = g[lang].get("features", [])
    if not features:
        return ""
    cards = []
    for feature in features:
        url = f"assets/{g['slug']}/{feature['image']}"
        cards.append(f"""<figure><a href="{url}"><img src="{url}" alt="{esc(feature['alt'])}"
          width="1280" height="720" loading="lazy" decoding="async"></a></figure>""")
    return f"""<section class="section-sm" aria-labelledby="features-h">
  <div class="container">
    <h2 class="sub-title" id="features-h">{esc(g[lang]['features_title'])}</h2>
    <div class="game-features">{''.join(cards)}</div>
  </div>
</section>
"""


def game_page(g, lang):
    s = STR[lang]
    t = g[lang]
    shots = g["shots"]
    n = len(shots)

    strip = ""
    if shots:
        imgs = "\n".join(f"      <li>{shot_img(g, u, i + 1, n, lang)}</li>" for i, u in enumerate(shots))
        track = "shot-track wide" if g["shot_wide"] else "shot-track"
        strip = f"""
<section class="section-sm" aria-labelledby="shots-h">
  <div class="container shots-head">
    <h2 class="sub-title" id="shots-h">{s['shots']}</h2>
    <div class="shot-nav">
      <button type="button" class="nav-btn" data-dir="-1" aria-label="{s['prev']}" aria-controls="shots-track">{icon('left', 18)}</button>
      <button type="button" class="nav-btn" data-dir="1" aria-label="{s['next']}" aria-controls="shots-track">{icon('right', 18)}</button>
    </div>
  </div>
  <ul class="{track}" id="shots-track" tabindex="0" aria-label="{s['shots']}">
{imgs}
  </ul>
</section>
"""

    plats = " · ".join(g["platforms"])
    rows = [(s["i_dev"], "Sardina Studio"), (s["i_platform"], esc(plats)),
            (s["i_features"], esc(" · ".join(t["facts"])))]
    if g["store"]:
        rows.append((s["i_download"],
                     f'<a href="{g["store"]}" rel="noopener">Google Play{icon("ext", 14)}</a>'))
    rows.append((s["i_privacy"], f'<a href="{page_name("privacy", lang)}">{s["privacy"]}</a>'))
    info = "\n".join(f"      <div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in rows)
    others = "\n".join(
        f"""      <li><a href="{page_name(o['slug'], lang)}"><img src="assets/{o['icon']}" alt="" width="160" height="160" loading="lazy"><span>{esc(o[lang]['name'])}</span></a></li>"""
        for o in GAMES if o is not g)

    body = f"""<main id="main">

<section class="key" style="--c:{g['accent']}">
  <div class="key-inner">
    <div class="key-body">
      <img class="key-icon" src="assets/{g['icon']}" alt="" width="160" height="160">
      <h1 class="key-name">{esc(t['name'])}</h1>
      <p class="key-line">{esc(t['tagline'])}</p>
      <div class="cta">
        {store_link(g, lang, "btn btn-primary", s['store_long'])}
        <a class="btn btn-ghost" href="#help">{s['support']}</a>
      </div>
    </div>
    <div class="key-art">{showcase(g, lang, "hero")}</div>
  </div>
</section>

<section class="section-sm">
  <div class="container narrow">
    <h2 class="sub-title">{s['about_game']}</h2>
    <p class="g-blurb">{esc(t['blurb'])}</p>
  </div>
</section>
{strip}{game_features(g, lang)}
<section class="section-sm">
  <div class="container narrow">
    <h2 class="sub-title">{s['info']}</h2>
    <dl class="info">
{info}
    </dl>
    <p class="help-row" id="help"><span>{s['help']}</span>
      <a href="{topic_mail(lang, 'bug', t['name'])}">{s['h_bug']}</a>
      <a href="{topic_mail(lang, 'other', t['name'])}">{s['h_other']}</a>
      <a href="{page_name('support', lang)}#faq">{s['faq']}</a>
      <a href="{page_name('delete-account', lang)}">{s['delete']}</a></p>
  </div>
</section>

<section class="section-sm more" aria-labelledby="more-h">
  <div class="container">
    <h2 class="sub-title" id="more-h">{s['more_games']}</h2>
    <ul class="mini-row">
{others}
    </ul>
  </div>
</section>

</main>"""
    return shell(lang, title=t["name"] + " · Sardina Studio", desc=t["tagline"],
                 path=page_name(g["slug"], lang), alt=page_name(g["slug"], other(lang)),
                 body=body, here=g["slug"], body_class="p-game has-hero", preload=preload_for(g))


# ── 고객지원 ─────────────────────────────────────────────────────────────
def faq(lang):
    """자주 묻는 질문 — (묶음 id, 제목, [(질문 id, 질문, 답 HTML)]).

    답은 이미 공개한 문서(개인정보처리방침·계정 삭제)와 구글 공식 안내에서만 가져왔다.
    우리가 지킬지 모르는 약속(답장 기한·환불 보장·복구 보장)은 안 적는다
    (2026-08-30 «영업일 3일» 을 뺀 것과 같은 이유)."""
    dele, priv = page_name("delete-account", lang), page_name("privacy", lang)
    bug_mail, pay_mail, rest_mail = (topic_mail(lang, k) for k in ("bug", "payment", "restore"))
    if lang == "ko":
        return [
            ("bug", "버그·오류", [
                ("bug-report", "게임이 멈추거나 이상하게 동작해요.",
                 f"""<p>아래 내용을 함께 보내 주시면 원인을 찾는 데 큰 도움이 됩니다.</p>
<ul><li>게임 이름</li><li>기기 모델명과 Android 버전</li><li>앱 버전</li>
<li>언제, 무엇을 하다가 생겼는지</li><li>스크린샷이나 화면 녹화(있으면)</li></ul>
<p><a href="{bug_mail}">버그 신고 메일 쓰기</a></p>"""),
                ("app-version", "앱 버전은 어디서 보나요?",
                 "<p>Android <b>설정 › 애플리케이션</b>에서 게임을 고르면 화면 아래쪽에 버전이 "
                 "나옵니다. 기기마다 메뉴 이름은 조금 다를 수 있습니다.</p>"),
            ]),
            ("payment", "결제·환불", [
                ("missing-item", "결제했는데 아이템이 들어오지 않았어요.",
                 f"""<p>Google Play 영수증 메일에 있는 <b>주문 번호</b>와 게임 이름, 구매한 날짜와
시각을 적어 메일로 보내 주세요.</p>
<p><a href="{pay_mail}">결제 문의 메일 쓰기</a></p>"""),
                ("refund", "환불받고 싶어요.",
                 f"""<p>결제는 Google Play 가 처리하며, 스튜디오는 카드 정보를 받지 않습니다.
환불은 Google Play 고객센터의 <a href="{REFUND_URL['ko']}" rel="noopener">«Google Play에서 환불 요청하기»</a>
안내에 따라 요청하실 수 있습니다.</p>
<p>Google 은 구매한 지 48시간이 지난 항목은 개발자에게 문의하라고 안내합니다. 이때는
주문 번호를 적어 메일로 보내 주세요.</p>"""),
            ]),
            ("restore", "데이터 복구", [
                ("lost-progress", "기기를 바꾸거나 앱을 지웠더니 기록이 사라졌어요.",
                 f"""<p>서버 백업은 <b>구글 계정을 연결한 경우에만</b> 이루어집니다. 연결하지 않았다면
기록은 기기에만 저장되어, 앱을 지우면 함께 사라집니다
(<a href="{priv}#s3">개인정보처리방침 3항</a>).</p>
<p>구글 계정을 연결해 두셨는데 기록이 보이지 않으면 게임 이름과 상황을 적어 메일로 알려 주세요.</p>
<p><a href="{rest_mail}">복구 문의 메일 쓰기</a></p>"""),
            ]),
            ("account", "계정 삭제·개인정보", [
                ("delete", "계정과 데이터를 지우고 싶어요.",
                 f"""<p>요청하는 법과 지워지는 것·남는 것을 <a href="{dele}">계정 삭제</a> 안내에
정리해 두었습니다.</p>"""),
                ("ads", "맞춤 광고를 받고 싶지 않아요.",
                 f"""<p>Android <b>설정 › 개인정보 보호 › 광고</b>에서 광고 ID 를 삭제하거나 재설정할 수
있습니다. 자세한 내용은 <a href="{priv}#s7">개인정보처리방침 7항</a>을 보세요.</p>"""),
                ("data", "게임이 어떤 정보를 다루나요?",
                 f"""<p>스튜디오의 모든 게임에 적용되는 <a href="{priv}">개인정보처리방침</a>에 적었습니다.
게임별로 처리하는 항목은 각 게임의 Google Play 스토어 페이지 «데이터 보안» 항목에서
확인하실 수 있습니다.</p>"""),
            ]),
        ]
    if lang == "ja":
        return [
            ("bug", "不具合・エラー", [
                ("bug-report", "ゲームが止まる、動作がおかしい。",
                 f"""<p>次の内容を一緒にお送りいただくと、原因の特定にとても役立ちます。</p>
<ul><li>ゲーム名</li><li>端末の機種名と Android のバージョン</li><li>アプリのバージョン</li>
<li>いつ、何をしているときに起きたか</li><li>スクリーンショットや画面録画(あれば)</li></ul>
<p><a href="{bug_mail}">不具合報告のメールを書く</a></p>"""),
                ("app-version", "アプリのバージョンはどこで確認できますか？",
                 "<p>Android の<b>設定 › アプリ</b>でゲームを選ぶと、画面の下のほうにバージョンが"
                 "表示されます。端末によってメニュー名が少し異なる場合があります。</p>"),
            ]),
            ("payment", "お支払い・返金", [
                ("missing-item", "購入したのにアイテムが届きません。",
                 f"""<p>Google Play の領収書メールにある<b>注文番号</b>と、ゲーム名、購入した日時を
メールでお送りください。</p>
<p><a href="{pay_mail}">お支払いについてメールを書く</a></p>"""),
                ("refund", "返金してほしい。",
                 f"""<p>お支払いは Google Play が処理しており、スタジオはカード情報を受け取りません。
返金は Google Play ヘルプの <a href="{REFUND_URL['ja']}" rel="noopener">「Google Play で払い戻しをリクエストする」</a>
の案内に沿ってリクエストできます。</p>
<p>Google は、購入から48時間を過ぎた項目についてはデベロッパーに問い合わせるよう案内しています。
その場合は注文番号を添えてメールでお送りください。</p>"""),
            ]),
            ("restore", "データの復旧", [
                ("lost-progress", "機種変更やアプリの削除で記録が消えました。",
                 f"""<p>サーバーへのバックアップは <b>Google アカウントを連携した場合のみ</b>行われます。
連携していない場合、記録は端末にのみ保存され、アプリを削除すると一緒に消えます
(<a href="{priv}#s3">プライバシーポリシー 第3項</a>)。</p>
<p>Google アカウントを連携していたのに記録が表示されない場合は、ゲーム名と状況をメールでお知らせください。</p>
<p><a href="{rest_mail}">復旧についてメールを書く</a></p>"""),
            ]),
            ("account", "アカウント削除・個人情報", [
                ("delete", "アカウントとデータを削除したい。",
                 f"""<p>依頼の方法と、削除されるもの・残るものを<a href="{dele}">アカウント削除</a>の案内に
まとめています。</p>"""),
                ("ads", "パーソナライズ広告を受け取りたくない。",
                 f"""<p>Android の<b>設定 › プライバシー › 広告</b>で広告 ID を削除またはリセットできます。
詳しくは<a href="{priv}#s7">プライバシーポリシー 第7項</a>をご覧ください。</p>"""),
                ("data", "ゲームはどのような情報を扱いますか？",
                 f"""<p>スタジオのすべてのゲームに適用される<a href="{priv}">プライバシーポリシー</a>に記載しています。
ゲームごとに扱う項目は、各ゲームの Google Play ストアページの「データ セーフティ」でご確認いただけます。</p>"""),
            ]),
        ]
    return [
        ("bug", "Bugs & errors", [
            ("bug-report", "The game freezes or behaves oddly.",
             f"""<p>Sending these along helps us find the cause much faster:</p>
<ul><li>Game name</li><li>Device model and Android version</li><li>App version</li>
<li>When it happened and what you were doing</li><li>A screenshot or screen recording, if you have one</li></ul>
<p><a href="{bug_mail}">Email a bug report</a></p>"""),
            ("app-version", "Where do I find the app version?",
             "<p>In Android <b>Settings › Apps</b>, pick the game — the version is shown near the "
             "bottom. Menu names can differ slightly between devices.</p>"),
        ]),
        ("payment", "Payments & refunds", [
            ("missing-item", "I paid but did not receive my item.",
             f"""<p>Email us the <b>order number</b> from your Google Play receipt, the game name, and the
date and time of purchase.</p>
<p><a href="{pay_mail}">Email about a payment</a></p>"""),
            ("refund", "I would like a refund.",
             f"""<p>Payments are processed by Google Play; the studio never receives card details.
You can request a refund by following Google Play Help's
<a href="{REFUND_URL['en']}" rel="noopener">“Request a refund on Google Play”</a> guide.</p>
<p>Google asks you to contact the developer for items bought more than 48 hours ago. In that
case, email us with your order number.</p>"""),
        ]),
        ("restore", "Data recovery", [
            ("lost-progress", "I changed phones or reinstalled, and my progress is gone.",
             f"""<p>Cloud backup only happens <b>if you linked a Google account</b>. Without it, progress
is kept on the device only and is removed when the app is uninstalled
(<a href="{priv}#s3">Privacy Policy, section 3</a>).</p>
<p>If you did link a Google account and still cannot see your progress, email us with the game
name and what happened.</p>
<p><a href="{rest_mail}">Email about recovery</a></p>"""),
        ]),
        ("account", "Account & privacy", [
            ("delete", "I want to delete my account and data.",
             f"""<p>How to ask, and what is deleted or kept, is set out on the
<a href="{dele}">Delete your account</a> page.</p>"""),
            ("ads", "I do not want personalised ads.",
             f"""<p>On Android, go to <b>Settings › Privacy › Ads</b> to delete or reset your advertising
ID. See <a href="{priv}#s7">Privacy Policy, section 7</a> for details.</p>"""),
            ("data", "What information do the games handle?",
             f"""<p>It is set out in the <a href="{priv}">Privacy Policy</a>, which covers every game by
the studio. What each game handles is listed in the Data safety section of its Google Play
listing.</p>"""),
        ]),
    ]

def support_page(lang):
    s = STR[lang]
    groups = faq(lang)
    jump = "\n".join(f'      <a href="#{gid}">{esc(title)}</a>' for gid, title, _ in groups)
    faq_html = []
    for gid, title, items in groups:
        qs = "\n".join(
            f"""      <details class="faq" id="{qid}">
        <summary>{esc(q)}</summary>
        <div class="faq-body">{a}</div>
      </details>""" for qid, q, a in items)
        faq_html.append(f"""    <div class="faq-group" id="{gid}">
      <h3>{esc(title)}</h3>
{qs}
    </div>""")
    game_opts = "\n".join(
        f'          <option value="{esc(g[lang]["name"])}">{esc(g[lang]["name"])}</option>'
        for g in GAMES)
    topic_opts = "\n".join(
        f'          <option value="{k}">{esc(v[0])}</option>' for k, v in s["topics"].items())
    # 메일 틀은 파이썬 표 하나에서 나온다 — JS 에 따로 적으면 두 벌이 되어 어긋난다
    cfg = json.dumps(dict(
        mail=MAIL,
        topics={k: dict(label=v[0], body=v[1]) for k, v in s["topics"].items()},
        copied=s["c_copied"], copy_fail=s["c_copy_fail"],
    ), ensure_ascii=False).replace("</", "<\\/")
    generic = topic_mail(lang, "bug")

    body = f"""<main id="main">

<section class="page-head">
  <div class="container">
    <p class="kicker" lang="en">SUPPORT</p>
    <h1>{s['s_h1']}</h1>
    <p class="lede">{s['s_lede']}</p>
    <nav class="jump" aria-label="{s['faq']}">
{jump}
      <a href="#contact">{s['c_h']}</a>
    </nav>
  </div>
</section>

<section class="section-sm">
  <div class="container support-grid">
    <div class="faq-col" id="faq">
      <h2 class="sub-title">{s['faq']}</h2>
{chr(10).join(faq_html)}
    </div>

    <aside class="contact-box" id="contact" aria-labelledby="contact-h">
      <h2 class="sub-title" id="contact-h">{s['c_h']}</h2>
      <p class="cc-addr"><a href="mailto:{MAIL}">{MAIL}</a></p>
      <p class="cc-copy-row"><button type="button" class="btn btn-ghost btn-sm" data-copy="{MAIL}">{icon('copy', 16)}{s['c_copy']}</button>
        <span class="copy-status" role="status" aria-live="polite"></span></p>
      <div class="composer" data-composer>
        <p>{s['c_p']}</p>
        <label>{s['c_game']}
          <select name="game">
            <option value="">{s['c_none']}</option>
{game_opts}
          </select>
        </label>
        <label>{s['c_topic']}
          <select name="topic">
{topic_opts}
          </select>
        </label>
        <p class="composer-subject">{s['c_subject']}: <output data-subject></output></p>
        <a class="btn btn-primary btn-block" data-mailto href="{generic}">{s['c_btn']}</a>
      </div>
      <p class="cc-nojs"><a class="btn btn-primary btn-block" href="{generic}">{s['c_btn']}</a></p>
      <p class="cc-note">{s['c_note']}</p>
      <script type="application/json" id="composer-data">{cfg}</script>
    </aside>
  </div>
</section>

</main>"""
    desc = {"ko": "Sardina Studio 고객지원 — 자주 묻는 질문, 버그 신고, 결제·환불, 데이터 복구, 계정 삭제.",
            "en": "Sardina Studio Support — FAQ, bug reports, payments and refunds, data recovery, account deletion.",
            "ja": "Sardina Studio サポート — よくある質問、不具合の報告、お支払い・返金、データの復旧、アカウント削除。"}[lang]
    return shell(lang, title=s["s_title"] + " · Sardina Studio", desc=desc,
                 path=page_name("support", lang), alt=page_name("support", other(lang)),
                 body=body, here="support", body_class="p-support")


# ── 계정 삭제 ────────────────────────────────────────────────────────────
def delete_page(lang):
    """
    계정 삭제 안내. **구글 플레이가 요구하는 웹 리소스다.**

    계정을 만들 수 있는 앱은 «앱 안 경로» 와 «웹 링크» 를 **둘 다** 내야 하고,
    웹 쪽은 «눈에 띄고 찾기 쉬워야» 한다. 개인정보처리방침 안에 한 줄로 묻어
    두면 그 조건을 못 채운다 — 그래서 장을 따로 뺐다.
    (support.google.com/googleplay/android-developer/answer/13327111)

    자동 삭제 시스템은 안 만든다. 구글이 «메일로 요청받는 것» 을 명시적으로
    허용한다 — *"a customer service email or a form they can submit a request
    through"*.

    ★ <main> 안의 글은 법적 문구다 — 사장님 확인 없이는 고치지 않는다.
      냥토리 절(게임 안 삭제 · 게스트 · 남는 기록과 기간)은 개인정보처리방침 7항과 같은 말이어야 한다.
    """
    if lang == "ko":
        title = "계정 삭제"
        body = f"""<main class="page">
 <div class="read">

  <div class="hero doc">
    <p class="eyebrow">Sardina Studio</p>
    <h1>계정 삭제</h1>
    <p class="lede">Sardina Studio 게임의 계정과 저장된 데이터를
      <strong>삭제해 드립니다.</strong> 아래 주소로 메일 주시면 됩니다.</p>
  </div>

  <section id="how">
    <h2><span class="num">01</span> 요청하는 법</h2>

    <div class="callout">
      <p><strong><a href="mailto:{MAIL}?subject=계정%20삭제%20요청">{MAIL}</a></strong>
      으로 메일을 보내 주세요. 아래 둘을 적어 주시면 빠릅니다.</p>
    </div>

    <ul>
      <li><b>게임 이름</b> — 예: 냥토리</li>
      <li><b>로그인에 쓰신 구글 계정 주소</b> — 그 계정으로 저장된 것을 찾습니다.</li>
    </ul>

    <p>본인 확인을 위해 <b>요청하신 메일 주소가 로그인에 쓰신 구글 계정과
    같아야 합니다.</b> 다르면 확인을 위해 한 번 더 여쭐 수 있습니다.</p>

    <h3>냥토리 (Nyangtori: Idle)</h3>
    <ul>
      <li><b>게임 안에서 바로</b> — <b>설정 &gt; 계정 삭제</b>를 누르면 서버의 계정과 데이터가
          바로 지워집니다. 메일을 보내실 필요가 없습니다.</li>
      <li><b>메일로</b> — 게임에 들어갈 수 없으면 위 주소로 요청해 주세요.
          게스트 계정(구글 계정에 연결하지 않은 계정)은 구글 계정 주소 대신
          <b>게임 안 닉네임</b>을 적어 주세요.</li>
    </ul>
  </section>

  <section id="what">
    <h2><span class="num">02</span> 무엇이 지워지나</h2>

    <table>
      <thead><tr><th>지워지는 것</th><th>남는 것</th></tr></thead>
      <tbody>
        <tr>
          <td>계정 식별자, 서버에 백업된 게임 기록(점수·재화·진행), 닉네임,
              순위표 기록, 우편함</td>
          <td>결제 영수증 — <b>법으로 5년간 보관해야 합니다</b>
              (전자상거래법). 게임 진행과는 이어지지 않습니다</td>
        </tr>
      </tbody>
    </table>

    <p><b>기기에 저장된 것은 앱을 지우면 함께 사라집니다.</b>
    서버 쪽만 이 요청으로 지워집니다.</p>

    <h3>냥토리에서 남는 기록과 기간</h3>
    <p>계정을 지워도 아래 기록은 적힌 기간 동안 남았다가 자동으로 지워집니다.</p>
    <table>
      <thead><tr><th>남는 기록</th><th>기간</th></tr></thead>
      <tbody>
        <tr><td>결제 · 루비가 오간 거래, 루비 · 열쇠 뽑기 기록 (가명으로 보관)</td>
            <td><b>5년</b> — 전자상거래법 시행령 제6조</td></tr>
        <tr><td>광고 · 무료 뽑기 기록 (가명으로 보관)</td>
            <td><b>1년</b> — 확률 관련 분쟁 처리</td></tr>
        <tr><td>접속 기록 (접속 일시 · IP 주소)</td>
            <td><b>3개월</b> — 통신비밀보호법 시행령 제41조</td></tr>
        <tr><td>거래 기록 (뽑기 · 합성 · 우편 수령 등의 처리 결과)</td>
            <td><b>31일</b></td></tr>
        <tr><td>서버 운영 기록</td><td><b>30일</b></td></tr>
        <tr><td>이용 통계 · 오류 기록</td>
            <td>이용 통계 최대 <b>14개월</b>, 오류 기록 <b>90일</b></td></tr>
      </tbody>
    </table>
  </section>

  <section id="when">
    <h2><span class="num">03</span> 처리</h2>
    <p>요청을 확인한 뒤 처리하고 결과를 회신드립니다.
    한 번 지운 것은 <b>되돌릴 수 없습니다.</b></p>
  </section>

  <p class="back"><a href="{page_name('privacy', lang)}">← 개인정보처리방침</a></p>

 </div>
</main>"""
        desc = "Sardina Studio 게임의 계정 및 데이터 삭제를 요청하는 방법."
    elif lang == "ja":
        # 한국어 본문을 뜻 그대로 옮긴 것 — 본문을 고치면 세 언어를 같이 고친다.
        title = "アカウント削除"
        body = f"""<main class="page">
 <div class="read">

  <div class="hero doc">
    <p class="eyebrow">Sardina Studio</p>
    <h1>アカウント削除</h1>
    <p class="lede">Sardina Studio のゲームのアカウントと保存されたデータを
      <strong>削除いたします。</strong> 下記のアドレスまでメールでご連絡ください。</p>
  </div>

  <section id="how">
    <h2><span class="num">01</span> 依頼の方法</h2>

    <div class="callout">
      <p><strong><a href="mailto:{MAIL}?subject=Account%20deletion%20request">{MAIL}</a></strong>
      までメールをお送りください。次の2点をご記入いただくとスムーズです。</p>
    </div>

    <ul>
      <li><b>ゲーム名</b> — 例: ニャントリ</li>
      <li><b>ログインに使った Google アカウントのアドレス</b> — そのアカウントで保存されたデータを探します。</li>
    </ul>

    <p>ご本人確認のため、<b>ご依頼のメールアドレスはログインに使った Google アカウントと
    同じである必要があります。</b> 異なる場合は、確認のためもう一度お尋ねすることがあります。</p>

    <h3>ニャントリ (Nyangtori: Idle)</h3>
    <ul>
      <li><b>ゲーム内ですぐに</b> — <b>設定 &gt; アカウント削除</b>を押すと、サーバー上のアカウントと
          データが直ちに削除されます。メールを送る必要はありません。</li>
      <li><b>メールで</b> — ゲームに入れない場合は、上記のアドレスまでご依頼ください。
          ゲストアカウント(Google アカウントに連携していないアカウント)の場合は、
          Google アカウントのアドレスの代わりに<b>ゲーム内のニックネーム</b>をご記入ください。</li>
    </ul>
  </section>

  <section id="what">
    <h2><span class="num">02</span> 削除されるもの</h2>

    <table>
      <thead><tr><th>削除されるもの</th><th>残るもの</th></tr></thead>
      <tbody>
        <tr>
          <td>アカウント識別子、サーバーにバックアップされたゲームの記録(スコア・通貨・進行状況)、
              ニックネーム、ランキングの記録、メールボックス</td>
          <td>決済の領収情報 — <b>韓国の法律により5年間の保管が義務づけられています</b>。
              ゲームの進行状況とは紐づきません</td>
        </tr>
      </tbody>
    </table>

    <p><b>端末に保存されたデータは、アプリを削除すると一緒に消えます。</b>
    このご依頼で削除されるのはサーバー側のデータです。</p>

    <h3>ニャントリで残る記録と期間</h3>
    <p>アカウントを削除しても、次の記録は記載の期間だけ残り、その後自動的に削除されます。</p>
    <table>
      <thead><tr><th>残る記録</th><th>期間</th></tr></thead>
      <tbody>
        <tr><td>決済・ルビーのやり取りが発生した取引、ルビー・鍵によるガチャの記録(仮名で保管)</td>
            <td><b>5年</b> — 韓国 電子商取引法施行令 第6条</td></tr>
        <tr><td>広告・無料ガチャの記録(仮名で保管)</td>
            <td><b>1年</b> — 確率に関する紛争への対応</td></tr>
        <tr><td>接続記録(接続日時・IP アドレス)</td>
            <td><b>3か月</b> — 韓国 通信秘密保護法施行令 第41条</td></tr>
        <tr><td>取引記録(ガチャ・合成・メール受け取りなどの処理結果)</td>
            <td><b>31日</b></td></tr>
        <tr><td>サーバー運用記録</td><td><b>30日</b></td></tr>
        <tr><td>利用統計・エラー記録</td>
            <td>利用統計は最大<b>14か月</b>、エラー記録は<b>90日</b></td></tr>
      </tbody>
    </table>
  </section>

  <section id="when">
    <h2><span class="num">03</span> 処理について</h2>
    <p>ご依頼を確認したうえで処理し、結果をご返信します。
    一度削除したものは<b>元に戻せません。</b></p>
  </section>

  <p class="back"><a href="{page_name('privacy', lang)}">← プライバシーポリシー</a></p>

 </div>
</main>"""
        desc = "Sardina Studio のゲームのアカウントとデータの削除を依頼する方法。"
    else:
        title = "Delete your account"
        body = f"""<main class="page">
 <div class="read">

  <div class="hero doc">
    <p class="eyebrow">Sardina Studio</p>
    <h1>Delete your account</h1>
    <p class="lede">We will <strong>delete your account and saved data</strong>
      for any Sardina Studio game. Just send us an email.</p>
  </div>

  <section id="how">
    <h2><span class="num">01</span> How to request</h2>

    <div class="callout">
      <p>Email <strong><a href="mailto:{MAIL}?subject=Account%20deletion%20request">{MAIL}</a></strong>.
      Including the two items below helps us act faster.</p>
    </div>

    <ul>
      <li><b>Game name</b> — for example, Nyangtori: Idle</li>
      <li><b>The Google account you signed in with</b> — we use it to find your saved data.</li>
    </ul>

    <p>To verify it is really you, <b>please write from the same Google account
    you signed in with.</b> If it differs we may ask one follow-up question.</p>

    <h3>Nyangtori: Idle</h3>
    <ul>
      <li><b>In the game, right away</b> — tap <b>Settings &gt; Delete account</b>. Your server
          account and data are deleted immediately. No email is needed.</li>
      <li><b>By email</b> — if you cannot open the game, write to the address above.
          For a guest account (one not linked to a Google account), give us your
          <b>in-game nickname</b> instead of a Google account address.</li>
    </ul>
  </section>

  <section id="what">
    <h2><span class="num">02</span> What gets deleted</h2>

    <table>
      <thead><tr><th>Deleted</th><th>Kept</th></tr></thead>
      <tbody>
        <tr>
          <td>Account identifier, game data backed up on our servers
              (scores, currency, progress), nickname, leaderboard entries, mailbox</td>
          <td>Purchase receipts — <b>Korean law requires us to keep these for
              5 years</b>. They are not linked back to your game progress</td>
        </tr>
      </tbody>
    </table>

    <p><b>Anything stored on your device is removed when you uninstall the app.</b>
    This request covers the server side.</p>

    <h3>Nyangtori: records that are kept, and for how long</h3>
    <p>Even after your account is deleted, the records below stay for the period shown
    and are then deleted automatically.</p>
    <table>
      <thead><tr><th>Kept</th><th>Period</th></tr></thead>
      <tbody>
        <tr><td>Transactions involving payments or rubies, and ruby/key draws (kept under a pseudonym)</td>
            <td><b>5 years</b> — Korean E-Commerce Consumer Protection Act Enforcement Decree, Art. 6</td></tr>
        <tr><td>Ad and free draw records (kept under a pseudonym)</td>
            <td><b>1 year</b> — handling probability disputes</td></tr>
        <tr><td>Access logs (access time and IP address)</td>
            <td><b>3 months</b> — Korean Protection of Communications Secrets Act Enforcement Decree, Art. 41</td></tr>
        <tr><td>Transaction records (results of draws, merges, mail claims and so on)</td>
            <td><b>31 days</b></td></tr>
        <tr><td>Server operation logs</td><td><b>30 days</b></td></tr>
        <tr><td>Usage statistics and crash reports</td>
            <td>Usage statistics up to <b>14 months</b>, crash reports <b>90 days</b></td></tr>
      </tbody>
    </table>
  </section>

  <section id="when">
    <h2><span class="num">03</span> After you send it</h2>
    <p>We process the request once we have confirmed it, and reply when it is done.
    Deletion <b>cannot be undone.</b></p>
  </section>

  <p class="back"><a href="{page_name('privacy', lang)}">← Privacy Policy</a></p>

 </div>
</main>"""
        desc = "How to request deletion of your Sardina Studio game account and data."

    return shell(lang, title=title + " · Sardina Studio", desc=desc,
                 path=page_name("delete-account", lang),
                 alt=page_name("delete-account", other(lang)),
                 body=body, here="delete", body_class="p-doc")


# ── 개인정보처리방침 · 이용약관 — 손으로 쓴 본문, 껍데기만 갈아 끼운다 ───────────
def legal_page(slug, lang):
    # 본문(<main>…</main>)·제목·설명은 파일에 적힌 그대로 옮긴다. 법적 문구라
    # 이 도구가 한 글자도 만들거나 고치지 않는다. 고칠 때는 html 파일의 <main> 안을 고친다.
    # 이용약관(terms)은 2026-10-13 에 같은 방식으로 붙였다 — 게임의 첫 실행 동의 창 › 가 이 주소를 연다.
    name = page_name(slug, lang)
    src = io.open(os.path.join(OUT, name), encoding="utf-8").read()
    main = re.search(r"<main\b.*?</main>", src, flags=re.S).group(0)
    title = html.unescape(re.search(r"<title>(.*?)</title>", src, flags=re.S).group(1))
    desc = html.unescape(re.search(r'<meta name="description" content="(.*?)">', src).group(1))
    return shell(lang, title=title, desc=desc, path=name, alt=page_name(slug, other(lang)),
                 body=main, here=slug, body_class="p-doc p-" + slug)


# ── 404 ──────────────────────────────────────────────────────────────────
def not_found_page():
    # 깃허브 페이지는 없는 주소에 이 장을 준다. 어느 깊이의 주소에서 뜰지 모르므로
    # 안쪽 주소를 전부 사이트 뿌리(/sardinastudio/…) 기준으로 바꿔 찍는다 — 안 그러면
    # style.css 가 상대 경로로 깨진다. <base> 는 안 쓴다: <base> 를 달면 아이콘의
    # <use href="#i-…"> 까지 다른 문서를 가리키게 되어 아이콘이 통째로 사라진다.
    k, e = STR["ko"], STR["en"]
    body = f"""<main id="main" class="nf">
  <div class="container narrow">
    <p class="kicker">404</p>
    <h1>{k['nf_title']}</h1>
    <p>{k['nf_p']}</p>
    <p lang="en" class="nf-en">{e['nf_title']}. {e['nf_p']}</p>
    <p class="nf-links"><a class="btn btn-primary" href="./">{k['home']}</a>
      <a class="btn btn-ghost" href="index-en.html" lang="en">Home (English)</a>
      <a class="btn btn-ghost" href="index-ja.html" lang="ja">ホーム (日本語)</a></p>
  </div>
</main>"""
    page = shell("ko", title=k["nf_title"] + " · Sardina Studio", desc=k["nf_p"],
                 path="404.html", alt=None, body=body, body_class="p-404", noindex=True)
    page = re.sub(r'(href|src)="(?!https?:|mailto:|#|/)', lambda m: f'{m.group(1)}="{BASE}', page)
    return page.replace(f'"{BASE}./"', f'"{BASE}"')


# ── 사이트맵 ─────────────────────────────────────────────────────────────
def sitemap(pairs):
    # robots.txt 는 안 만든다 — 프로젝트 사이트라 /sardinastudio/robots.txt 는
    # 검색엔진이 안 읽는다(호스트 뿌리의 것만 읽는다). 사이트맵은 서치 콘솔에 직접 낸다.
    rows = []
    for ko, _ in pairs:
        v = variants(ko)
        alts = "\n".join(f'    <xhtml:link rel="alternate" hreflang="{l}" href="{abs_url(h)}"/>'
                         for l, h in v.items())
        for p in v.values():
            rows.append(f"""  <url><loc>{abs_url(p)}</loc>\n{alts}\n  </url>""")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(rows) + "\n</urlset>\n")


def write(name, text):
    with io.open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("  ", name)


if __name__ == "__main__":
    # hero 칸은 그 게임의 실제 스크린샷(shots) 중 하나만 된다 — 바깥 그림·만든 그림이 끼어들지 못하게
    for g in GAMES:
        if g.get("hero") and g["hero"] not in g["shots"]:
            raise SystemExit(f"{g['slug']} 의 hero 칸이 그 게임의 shots 에 없는 주소다: {g['hero']}")
    for g in GAME_PACKS:
        sync_game_pack(g)
    print("찍는다:")
    pairs = [("index.html", "index-en.html")]
    for lang in LANGS:
        write(index_href(lang), index_page(lang))
    for g in GAMES:
        for lang in LANGS:
            write(page_name(g["slug"], lang), game_page(g, lang))
        pairs.append((page_name(g["slug"], "ko"), page_name(g["slug"], "en")))
    for lang in LANGS:
        write(page_name("support", lang), support_page(lang))
        write(page_name("delete-account", lang), delete_page(lang))
    # 개인정보처리방침 · 이용약관은 두 장을 먼저 다 읽고 나서 쓴다(읽는 파일이 곧 쓰는 파일이다)
    for slug in ("privacy", "terms"):
        doc = {lang: legal_page(slug, lang) for lang in variants(slug + ".html")}
        for lang, text in doc.items():
            write(page_name(slug, lang), text)
    write("404.html", not_found_page())
    pairs += [("support.html", "support-en.html"),
              ("delete-account.html", "delete-account-en.html"),
              ("privacy.html", "privacy-en.html"),
              ("terms.html", "terms-en.html")]
    write("sitemap.xml", sitemap(pairs))
