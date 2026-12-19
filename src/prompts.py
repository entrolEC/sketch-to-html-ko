# 학습한 모델에 주는 지시문
SHORT = '이 손그림 화면을 HTML로 바꿔줘.'

# 학습하지 않은 모델은 우리 규칙을 모르므로 규칙과 예시를 함께 준다
DETAIL = '''이 손그림 화면을 HTML로 바꿔줘. 설명 없이 <body>부터 </body>까지만 출력해.
규칙:
- 휴대폰처럼 좁은 화면은 <body class="mobile">, 넓은 화면은 <body class="wide">
- 맨 위 메뉴는 <nav><b>상호</b><a>메뉴</a></nav>, 맨 아래 문구는 <footer>
- 내용 묶음은 <section>, 가운데 정렬이면 <section class="center">
- 제목은 h1, h2, h3, 문장은 p. 산 그림이나 X가 있는 상자는 <img>, 큰 것은 <img class="big">
- 두 줄 테두리 버튼은 <button>, 한 줄 테두리 버튼은 <button class="sub">, 옆으로 나란하면 <div class="row">로 묶음
- 입력칸은 <label>이름<input placeholder="안내 글"></label>, ▼가 있으면 <select><option>값</option></select>, 큰 칸은 <textarea placeholder="안내 글"></textarea>
- 체크박스는 <label class="check"><input type="checkbox">글</label>
- 카드는 <div class="card">, 여러 칸이면 <div class="cols2">, cols3, cols4로 묶음. 숫자 카드는 <div class="card stat"><b>숫자</b><p>이름</p></div>
- 목록은 <ul><li>글<span>오른쪽 글</span></li></ul>, 표는 <table>, 탭은 <div class="tabs"><a class="on">선택</a><a>탭</a></div>
- CSS와 style은 쓰지 않음'''
