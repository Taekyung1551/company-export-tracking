# 기업별 수출 트래킹

관세청 오픈API(공공데이터포털)로 기업별 HS코드 × 지역(시군구) 수출 데이터를 모아 GitHub Pages 대시보드로 보여줍니다.

- 대시보드: https://taekyung1551.github.io/company-export-tracking/
- 업데이트: 매월 15~22일 10:00 KST 자동 실행 (관세청 월간 확정치 공표 주기). Actions 탭에서 수동 실행 가능
- 데이터: `docs/data/*.json`

## 트래커 추가

`config/trackers.json` 에 항목을 추가하고 push 하면 데이터가 자동으로 수집됩니다.

| 필드 | 설명 |
|---|---|
| `id` | 영문 식별자 (파일명) |
| `company` / `product` | 표시용 이름 |
| `hs6` | HS 6단위 (시군구 API가 6단위만 지원) |
| `sido_cd` | 시도코드 (서울 11 등, 관세청조회코드 참고) |
| `region` | API 응답의 시군구명 그대로 (예: `서울특별시 강남구`) |
| `region_short` | 표시용 지역명 |
| `start_year` | 수집 시작 연도 |

## 데이터 기준

- 지역: 관세청_시군구별 품목별 수출입실적. 수출은 제조장소 우편번호 기준, 신고미화금액(천 달러 단위 공표 → ×1,000 환산)
- 전국: 관세청_품목별 국가별 수출입실적, 국가코드 생략 시 전 국가 합계(달러)
- 두 API 모두 1회 조회 1년 이내 → 연도별로 나눠 호출. 정정 반영을 위해 매 실행마다 전체 기간을 다시 받음
- 인증키는 저장소 Secret `DATA_GO_KR_KEY` (Decoding 키)

## 외국인 의료소비 (한국관광 데이터랩)

- `scripts/fetch_medical.py` → `docs/data/medical-tour.json` (진료과목 8종 × 글로벌+25개국, 2020-01~, 단위 백만원)
- 워크플로 `.github/workflows/medical.yml`: 매월 10~22일 11:00 KST 확인. 데이터랩 화면이 쓰는 JSON 엔드포인트(`/visualize/getTempleteData.do`, qid `BY_TH_MEDIC_003_001_AMT`)를 호출하므로 사이트 개편 시 수정이 필요할 수 있음.

## 브라질 국가별 수입트렌드 (Comex Stat)

- `scripts/fetch_brazil.py` → `docs/data/brazil-toxin.json` (NCM 3002.49.92, 국가별 월별 FOB·중량, 2022-01~). 휴젤 톡신 페이지의 탭에서 표시
- 워크플로 `.github/workflows/brazil.yml`: 매월 3~15일 11:20 KST 확인, 변경이 있을 때만 커밋
- 표시 국가는 수입 단가 $1,000~3,000/kg 기준으로 고정(영국·한국·독일·아일랜드, 2023년~). 기준을 벗어나거나 새로 충족하는 국가가 생기면 탭에 경고 문구가 표시됨 → `docs/index.html`의 `BR_CC` 수정

## 미국·태국 수입트렌드

- `scripts/fetch_us_toxin.py` → `docs/data/us-toxin.json` (UN Comtrade 공개 API, 미국의 한국산 HS 300249, 2023-01~). 미국은 다른 품목이 섞여 국가별 비교를 하지 않음
- `scripts/fetch_thailand.py` → `docs/data/thailand-toxin.json` (태국 상무부 API, 2022-01~). 한국 = 3002.49(201+990) + 3002.90.000.990, 아일랜드 = 톡신 전용 3002.49.00.201, 독일 = 3002.90.000.990. 영국은 제외
- 워크플로 `.github/workflows/thailand-us.yml`: 매월 6~31일 11:40 KST 확인, 변경이 있을 때만 커밋
