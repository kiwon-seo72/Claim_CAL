# Claim_CAL

Streamlit 케이스 관리, PostgreSQL 문서 저장, PDF 텍스트/이미지 OpenAI 사실 추출 시제품입니다.

## Railway 배포

1. GitHub 저장소를 Railway 서비스로 연결하고 PostgreSQL 서비스를 추가합니다.
2. 앱 서비스 Variables에서 `DATABASE_URL=${{Postgres.DATABASE_URL}}`(실제 DB 서비스 이름에 맞게 변경), `APP_PASSWORD`(긴 임의 비밀번호), `OPENAI_API_KEY`를 설정합니다. 선택적으로 `OPENAI_MODEL=gpt-4.1-mini`를 설정할 수 있습니다.
3. Start Command: `streamlit run app.py --server.address 0.0.0.0 --server.port $PORT --server.headless true`.
4. 배포 후 비밀번호로 로그인하여 케이스를 만들고 문서를 저장합니다.

기존 SQLite의 케이스는 자동 이전되지 않습니다. 백업 후 별도 마이그레이션이 필요합니다. 파일 원본은 PostgreSQL BYTEA에 저장되며 10MB 제한입니다. PDF는 처음 30쪽의 추출 가능한 텍스트를 최대 4만 자 분석합니다. 스캔 PDF는 이미지로 변환한 뒤 업로드하세요. AI는 문서의 사실을 추출하며 보험금 지급 판정을 자동 확정하지 않습니다.

`APP_PASSWORD`는 시제품의 단일 공유 비밀번호입니다. 고객 실데이터를 여러 사람이 쓰는 운영 서비스에는 계정별 인증, 접근 권한, 감사 기록, 암호화 및 보존/삭제 정책을 먼저 구현하세요.


## 판례 · 약관 지식 검색 (MVP)

- 기존 PostgreSQL과 별도 `kb_` 테이블을 사용합니다. 로그인 후 판례 · 약관 검색 메뉴에 검수 요약 2건이 자동 등록됩니다.
- 키워드 검색은 키 없이 사용 가능합니다. 검색 결과의 출처 원문 및 본문 유형을 확인하고 케이스에 연결하면 리포트 화면에 표시됩니다. 연결만 하며 담보 지급 판단이나 예상액을 변경하지 않습니다.
- 의미 검색과 AI 근거 요약은 사용자가 전송에 명시 동의한 공개·비식별 검색어 및 공개 근거에만 적용됩니다. 기존 Railway OPENAI_API_KEY 및 OPENAI_MODEL을 재사용합니다. 케이스 원본, 이름, 진료기록, 메모를 자동 전송하지 않습니다.
- 벡터 인덱스는 pgvector가 설치 가능한 PostgreSQL에서만 아래 CLI로 생성합니다. 미설치 상태는 키워드 검색으로 대체합니다. 비용이 발생하는 임베딩은 자동 실행하지 않습니다.
- 모든 약관 검색은 실제 계약 약관 확인을 대체하지 않습니다. 날짜 필터는 종료일 미확인 약관도 반환하므로 사용자가 버전을 확인해야 합니다.

### 공개 근거 수집 (관리자 CLI)

법제처 API 신청 후 LAW_API_OC를 환경변수로 설정합니다. 공식 안내: https://open.law.go.kr/LSO/openApi/guideResult.do?htmlName=precInfoGuide

    python knowledge.py seed
    python knowledge.py law-case 68589
    python knowledge.py import-json records.json --confirm-public-rights
    python knowledge.py import-policy metadata.json official-policy.pdf --confirm-public-rights
    python knowledge.py index-vectors --confirm-public-api-transfer

JSON 레코드의 필수 필드: source_key, kind (court_case/decision/law/policy), title, source_url (HTTPS), rights (public_official/authorized), body. 선택: tags, text_kind (source_text/reviewed_summary). 보험약관 메타데이터에는 insurer, product_name, effective_from (YYYY-MM-DD), 선택적으로 rider_name, effective_to를 기록합니다. PDF 가져오기에서는 body를 PDF 텍스트로 생성합니다. PDF 원본은 정상적인 파일 보관 정책으로 별도 보관해야 합니다. 문서 버전은 내용·메타데이터 SHA-256으로 중복 방지하며 포착한 이전 버전은 케이스 인용용으로 보존합니다.

관리자는 공식 제공 및 재이용 허락이 확인된 자료만 임포트하세요. 자동 크롤링 금지 사이트에서의 데이터 수집은 지원하지 않습니다. 공개 약관이라도 재사용 조건을 확인하고 필요한 경우 authorized로 기록하세요. 실제 고객 문서 또는 개인정보를 이 공용 지식 DB에 가져오지 마세요.

### 오프라인 검증

    python -m unittest discover -s tests -v

운영 DB 마이그레이션, 실시간 API 및 pgvector 검증은 스테이징 환경에서 별도로 실행합니다. 시제품의 공용 비밀번호는 실제 고객 데이터 운영에 부적합합니다.
