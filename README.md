# SNFEN 잠재지문 복원: Windows 오프라인 버전

인터넷 연결도, 설치도 필요 없습니다. 압축을 풀고 바로 실행하면 됩니다.

## 요구 사항
- Windows 10 또는 11, 64비트
- AVX를 지원하는 x64 CPU (2013년 이후 Intel/AMD 대부분)
- 디스크 여유 공간 약 2GB

Python, Visual C++ 런타임, 각종 라이브러리, 모델 가중치가 모두 이 폴더 안에 들어 있습니다.

## 1. 동작 확인
`test.bat`을 더블클릭합니다. 마지막에 `SELF-TEST OK`가 나오면 정상이고, 결과는 `out_test\` 폴더에 생깁니다.

## 2. 사용법
명령 프롬프트(cmd)를 열고 이 폴더로 이동한 뒤 실행합니다.

```
run.bat C:\지문폴더 --out C:\결과 --viz
run.bat 지문.png --out 결과 --dpi 1000
run.bat 지문.png --mask 지문_마스크.png --out 결과
```

옵션:
- `--dpi N`: 입력 해상도 (기본 500)
- `--mask auto|파일|폴더`: auto는 SUFS 자동 분할입니다. 폴더를 주면 `<이름>.fg.png` 또는 `<이름>.png`를 찾습니다.
- `--enhancer SNFEN|GBFEN`
- `--minutiae SBMEX|LEADER|none`
- `--viz`: 오버레이 이미지도 저장
- `--threads N`: CPU 스레드 수 (기본 4)

## 출력 파일 (이미지마다)
- `_enhanced.png`: 흰 융선
- `_enhanced_inverted.png`: 검은 융선 (감정·AFIS용)
- `_mask.png`
- `_minutiae.json`
- `_features500.npz`
- `summary.json`: 단계별 처리 시간

## 참고
- 방법: R. Cappelli, arXiv:2603.19004. 코드와 가중치는 pyfing (MIT, `LICENSE-pyfing`)입니다.
- 첫 실행은 모델을 불러오느라 몇 초 더 걸립니다.
- `samples\synthetic_fingerprint.png`는 실제 지문이 아닌 합성 패턴입니다(동작 확인용). 제3자 라이선스는 `THIRD_PARTY_NOTICES.md`를 보세요.
- 논문의 SD27 수치와 비교하려면 `--mask`로 정답 마스크를 직접 주세요.

## 다운로드
Releases의 `snfen-win64.zip`을 받으세요. 이 저장소에는 래퍼 소스만 있고, Python/라이브러리/가중치가 모두 든 실행 묶음은 release 파일입니다.
