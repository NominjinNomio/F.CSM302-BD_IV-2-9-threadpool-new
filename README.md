# IV-2-9 — Designing a Thread Pool (Worker activity)

**F.CSM302 Үйлдлийн систем · ШУТИС-МХТС · Бие даалт 1 ба 2**

Сурах бичиг: *Operating System Concepts* (Silberschatz, Galvin, Gagne, 10th ed., 2018), 7-р бүлэг, **Programming Project 1 — Designing a Thread Pool** (POSIX хувилбар).
UI дүрслэл: **Worker activity** — worker бүрийн `idle → running → completed` төлөвийг хугацааны явцад харуулна.

Энэ repository нь хоёр бие даалтын кодыг тусдаа хавтсанд хадгална. Хавтас бүр бие даан build хийгдэж, ажиллана.

| Хавтас | Бие даалт | Агуулга | Тест |
|---|---|---|---|
| [`BD_1/`](BD_1/) | Бие даалт 1 | Thread pool хэрэгжүүлэлт, CLI симулятор, Worker activity UI, БД1 тайлан, Manual | `make test` → 29 PASS |
| [`BD_2/`](BD_2/) | Бие даалт 2 (Final) | БД1-ийг II-4-2 багийн шүүмжийн дагуу сайжруулсан эцсийн хувилбар, Final Report, Manual, Poster | `make test` → 36 PASS |

## Зорилго

Pthreads, POSIX mutex, semaphore ашиглан номын API-тай (`pool_init`, `pool_submit`, `pool_shutdown`) thread pool хэрэгжүүлэх. Worker-ийн тоо, queue-ийн багтаамж, ачааллыг өөрчилж дахин турших, программын бодит үйл явдлын бүртгэлийг (trace) interactive UI дээр алхамчилж харуулах.

## Quick Start

Linux (Ubuntu 22.04+), WSL2 эсвэл macOS дээр `gcc`/`clang`, `make`, `python3` хэрэгтэй.

```bash
git clone https://github.com/NominjinNomio/F.CSM302-BD_IV-2-9-threadpool.git
cd F.CSM302-BD_IV-2-9-threadpool/BD_2     # эцсийн хувилбар (БД1-ийг үзэх бол BD_1)
make            # build/threadpool_sim ба build/client
make test       # бүх тест
make ui         # http://localhost:8000 нээгээд "▶ Ажиллуулах"
```

Командын мөрөөс:

```bash
./build/threadpool_sim -w 3 -q 5 -n 15 -d 200-800 -a 20-120 -s 42
./build/threadpool_sim -w 2 -q 3 -f tests/burst.txt -p retry
./build/client        # номын client.c жишээ
make tsan             # ThreadSanitizer-ээр race шалгах
```

macOS: `xcode-select --install` (clang, make). Windows: WSL2 (`wsl --install -d Ubuntu`) дотор дээрх командуудыг ажиллуулна.

## Хавтас бүрийн бүтэц

`BD_1/` ба `BD_2/` хоёулаа ижил бүтэцтэй:

```
src/threadpool.h, threadpool.c   Thread pool (номын API + pool_init_ex, trace)
src/main.c                       Туршилтын программ: CLI параметр, task үүсгэх, JSON trace, шалгалт
examples/client.c                Номын client.c-тэй ижил жишээ
tools/server.py                  UI ↔ C программыг холбох HTTP сервер (Python stdlib)
ui/index.html                    Worker activity UI (`make ui`)
docs/app/index.html              Сервергүй хувилбар (JS симуляц)
tests/                           Тестийн файлууд, run_tests.sh, verify_trace.py
docs/                            Тайлан, Manual, Poster (PDF)
```

## Гол шийдлүүд (хоёуланд нийтлэг)

| Номын шаардлага | Хэрэгжүүлэлт |
|---|---|
| `pool_init()` thread, mutex, semaphore үүсгэх | `pool_init()` = 3 worker, queue 10; `pool_init_ex(n, cap)` тохируулах боломжтой |
| `pool_submit()` → `enqueue()`, дүүрвэл 1 | Тойрог массив, дүүрвэл `1` буцааж `REJECT` бүртгэнэ (reject / retry бодлого) |
| `worker()` semaphore дээр хүлээж `dequeue()` → `execute()` | `sem_wait(work_available)` → mutex дор dequeue → mutex-ээс гадуур execute |
| Queue-г mutex-ээр хамгаалах | `qmutex` — enqueue/dequeue/тоолуур бүгд түүний дор |
| `pool_shutdown()` → thread-үүдийг зогсоож `pthread_join` | shutdown флаг + worker бүрт `sem_post` → үлдсэн task-уудыг гүйцээгээд гарна → `pthread_join` |

## Бие даалт 1

- Thread pool, CLI симулятор (`threadpool_sim`), номын `client.c` жишээ.
- Worker activity UI: worker карт, FIFO queue, timeline, алхамчилсан playback, 8 шалгалт.
- 29 тест (үндсэн, boundary, буруу оролт), ThreadSanitizer.
- Баримт: `BD_1/docs/IV-2-9_BD1_Report.pdf`, `BD_1/docs/IV-2-9_Manual.pdf`.

## Бие даалт 2 — БД1-ээс хийсэн өөрчлөлт

II-4-2 багийн шүүмжийн 6 саналыг нэгтгэж засав (5 зөвшөөрсөн, 1 хэсэгчлэн).

| Шүүмж | Өөрчлөлт | Нотолгоо |
|---|---|---|
| Retry горимд trace буфер дүүрч `VERIFY FAILED` | `trace()` буфер `realloc`-оор тэлнэ, `trace_dropped()`, 9 дэх шалгалт `trace_complete`; сервер exit≠0 үед `ok:false` | `retry_trace_overflow`, `retry_overflow_q2`, `srv_retry_overflow_ok` |
| Серверийн 60 с-ийн тооцоонд task ирэх зай ордоггүй | `check_estimate()` — ажиллах хугацаа ба сүүлийн task ирэх хугацааны их нь | `srv_far_arrival_rejected`, `srv_far_arrival_list_rejected` |
| README-д байхгүй файл заасан | README-ийн командыг засав | — |
| Хоёр `index.html`-ийн ялгаа тодорхойгүй | README, Manual-д ялгааг тайлбарлав | — |
| `t0_set` ашиглагдаагүй | `trace_now_us()` pool эхлээгүй үед 0 буцаана | `make test` |

Үр дүн: ижил 36 тест БД1-ийн код дээр 31 PASS / 5 FAIL, БД2-ын код дээр 36 PASS. Retry горимын 36 тохиргооноос БД1-д 3 нь FAIL, БД2-т 0. Гүйцэтгэл (makespan) өөрчлөгдөөгүй, ThreadSanitizer race илрээгүй.

Баримт: `BD_2/docs/IV-2-9_Final_Report.pdf`, `BD_2/docs/IV-2-9_Manual.pdf`, `BD_2/docs/IV-2-9_Poster.pdf`.

## AI ба бэлэн код ашигласан тухай

- Номын API нэр, бүтцийг (`pool_init/pool_submit/pool_shutdown`, `client.c`) сурах бичгээс авсан.
- Код, UI, тест, баримт бичгийн анхны хувилбарыг AI туслахын тусламжтай бэлтгэсэн; бүх кодыг уншиж, ажиллуулж, тестээр шалгасан.
- Гадны сан ашиглаагүй: C — libc/pthread; сервер — Python стандарт сан; UI — цэвэр HTML/JS.

## Гүйцэтгэгч

| Гишүүн | Оюутны код |
|---|---|
| Ц.Номинжин | B241940137 |
| Е.Айсауле | B221940407 |
| Б.Балжинням | B231940033 |
| М.Бат-Орших | B200930061 |
| Г.Хулан | B241940027 |
| Э.Энхсайхан | B242270097 |
