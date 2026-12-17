<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light"><title>내 전적 · 에픽세븐 월드 아레나</title>
<style>/*__STYLE__*/</style></head><body>
<svg width="0" height="0" aria-hidden="true" style="position:absolute"><defs>
<symbol id="crest" viewBox="0 0 68 68"><g fill="currentColor"><path d="M34 0l5 10-5 7-5-7zM3 10l18 8 8 13-17-7zm62 0L47 18l-8 13 17-7zM7 28l15 5 7 12-13-6zm54 0l-15 5-7 12 13-6zM17 44l11 5 6 9 6-9 11-5-17 23z"/><path d="M34 20l6 11-6 20-6-20z"/></g></symbol>
<symbol id="search" viewBox="0 0 24 24"><circle cx="10.4" cy="10.4" r="6.7"/><path d="M15 15l5.5 5.5"/></symbol>
<symbol id="info" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 11v5m0-9v.7"/></symbol>
<symbol id="download" viewBox="0 0 24 24"><path d="M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4"/></symbol>
<symbol id="arrow" viewBox="0 0 24 24"><path d="M9 5l7 7-7 7"/></symbol>
<symbol id="close" viewBox="0 0 24 24"><path d="M6 6l12 12M6 18L18 6"/></symbol>
<symbol id="shield" viewBox="0 0 24 24"><path d="M3 5l9-3 9 3v6q0 6-9 11-9-5-9-11z" fill="currentColor" stroke="white"/><path d="M9 11l2 2 4-4" stroke="white"/></symbol>
</defs></svg>
<header><div class="wrap top"><button class="logo" data-tab="home"><svg width="37" height="37"><use href="#crest"/></svg><span>EPIC SEVEN</span><b>전적 기록기</b></button><div class="toplinks"><button data-action="info"><svg class="ic"><use href="#info"/></svg>집계 기준</button><button data-action="download"><svg class="ic"><use href="#download"/></svg>CSV 저장</button></div></div></header>
<section class="banner">
<svg class="stars" viewBox="0 0 1450 220" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><defs>
<linearGradient id="horizon" x2="0" y2="1"><stop stop-color="#acc5ff" stop-opacity=".05"/><stop offset="1" stop-color="#152038" stop-opacity=".8"/></linearGradient>
<pattern id="spark" patternUnits="userSpaceOnUse" width="286" height="147"><g fill="#dbe4ff"><circle cx="34" cy="21" r="1"/><circle cx="236" cy="64" r=".7"/><circle cx="104" cy="139" r=".9"/><circle cx="212" cy="116" r=".8"/><circle cx="76" cy="100" r=".5"/><path d="M143 64l1.1 4 3.9 1-3.9 1-1.1 4-1-4-4-1 4-1z"/></g></pattern>
<g id="tower"><path d="M0 120V60h-4l8-18V22l5-5 3-34 4 34 5 5v20l8 18h-5v60z"/></g></defs>
<rect width="1450" height="220" fill="url(#spark)" opacity=".37"/>
<g fill="none" stroke="#e0cca1" transform="translate(912 116)" opacity=".34"><circle r="111" stroke-dasharray="1 7"/><circle r="135" stroke-width=".6"/><circle r="140" stroke-width=".5"/><circle r="165" stroke-width=".4"/><path d="M-191 0h382M0-190v380M-135 0L0-135 135 0 0 135Zm-29-113 29 57 29-57m-58 226L0 56l29 57M-75-76L74 74m1-150L-74 74" stroke-width=".6"/><circle r="5" cx="-135" fill="#f7dfaf"/><circle r="4" cx="135" fill="#f7dfaf"/></g>
<g fill="url(#horizon)"><path d="M0 131L110 87 202 146 329 99 421 134 534 87 570 114 621 98 741 160 922 124 1152 179 1346 81 1450 118V220H0Z"/></g>
<g fill="#111d35" opacity=".45"><path d="M0 192L150 144 337 200 502 150 592 180 742 142 839 158 909 112 967 155 1056 175 1256 141 1450 183V220H0Z"/><use href="#tower" transform="translate(898 57) scale(1.15)"/><use href="#tower" transform="translate(873 99) scale(.7)"/><use href="#tower" transform="translate(932 84) scale(.88)"/><use href="#tower" transform="translate(844 117) scale(.5)"/><use href="#tower" transform="translate(970 125) scale(.43)"/></g>
</svg>
<div class="wrap profile">
<button class="face" data-action="profile" aria-label="프로필 설정"><img id="avatar" alt="" hidden><svg id="defaultAvatar" aria-hidden="true"><use href="#crest"/></svg><i></i></button>
<div class="bio"><div class="season">WORLD ARENA</div><h1 id="nickname">내 전적</h1><button class="server" data-action="profile">프로필 설정 <svg class="ic"><use href="#arrow"/></svg></button></div>
<div id="stamp"></div></div></section>
<nav><div class="wrap" id="tabs"><button data-tab="home">종합 전적</button><button data-tab="heroes">영웅 분석</button><button data-tab="teams">조합 · 상대 분석</button><button data-tab="bans">밴 분석</button><button data-tab="games">경기 기록</button></div></nav>
<main class="wrap">
<div class="filters"><div class="seg" id="sources" hidden></div>
<div class="controls"><select id="period" aria-label="조회 기간"></select><select id="order" aria-label="선후픽"><option value="all">선후픽 전체</option><option value="first">선픽</option><option value="second">후픽</option><option value="unknown">미확인</option></select><button class="reset" data-action="reset">초기화</button></div></div>
<div id="stage"></div>
<footer><div id="foot"></div><a href="https://epic7.onstove.com/ko/gg/herorecord" target="_blank" rel="noopener noreferrer">공식 영웅 분석 ↗</a></footer>
</main><dialog id="detail" aria-label="상세 통계"><div id="contents"></div></dialog>
<script type="application/json" id="pool">/*__DATA__*/</script>
<script>/*__JS__*/</script></body></html>
