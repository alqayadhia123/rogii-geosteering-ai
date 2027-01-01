# ROGII Geosteering AI — Synthetic Research Harness

A reproducible, research-oriented scaffold for experimenting with wellbore TVT prediction using **fully synthetic data**.

> **Scope and integrity:** This repository is a standalone synthetic research project. It does not contain competition datasets, private well data, hidden labels, or claims of performance on real ROGII data. The synthetic generator is not evidence of compatibility with any external competition schema.

## Project status

- Synthetic data generator: source included.
- Physics-inspired geometric baseline: source included.
- GR/typewell matching correction: source included.
- Local evaluation and structural checks: source included.
- Real-data validation and geological generalization: **not established**.
- Reported historical synthetic RMSE values: illustrative, user-provided and not independently reproduced in this repository.

## Quick start

Python 3.10+ is recommended.

```bash
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1

pip install -r requirements.txt
python examples/generate_synthetic_data.py --out data/
python examples/check_dataset.py data/
python examples/baseline.py --data data/ --method lin_top --out submission_baseline.csv
python examples/tune_gr_match.py --data data/ --out best_params.json --folds 3
python examples/gr_match.py --data data/ --params best_params.json --out submission_gr.csv
python examples/evaluate.py --pred submission_baseline.csv --truth data/test_truth.csv
python examples/evaluate.py --pred submission_gr.csv --truth data/test_truth.csv
pytest -q
```

The evaluation command reads the local truth file only after predictions have been generated. Neither prediction script reads `test_truth.csv`.

Historical synthetic uploads and experiment bundles are preserved under `data/synthetic_uploads/`; exact duplicate root ZIP copies were removed. Browser screenshots are under `docs/assets/screenshots/`. See `data/synthetic_uploads/MANIFEST.csv` for original paths, Git blob hashes, and byte sizes.

## Repository layout

```text
.
├── .github/workflows/tests.yml
├── data/                       # local generated data and archived synthetic uploads
├── docs/
│   ├── baseline.md
│   ├── evaluation.md
│   ├── gr_matching_benchmark.md
│   ├── methodology.md
│   └── results.md
├── examples/
│   ├── baseline.py
│   ├── check_dataset.py
│   ├── evaluate.py
│   ├── generate_synthetic_data.py
│   └── gr_match.py
├── src/geosteering/
└── tests/
```

## Models

### Baseline
- `last_tvt`: carries forward the last observed TVT.
- `flat_top`: assumes the inferred top surface remains flat.
- `lin_top`: linearly extrapolates inferred top elevation over the last known samples.

### GR matching
`gr_match.py` starts from `lin_top`, searches local TVT shifts that reduce the mismatch between horizontal-well GR and a smoothed typewell GR curve, penalizes large shifts, then median-filters and interpolates offsets. This is a heuristic, not a calibrated geological inversion. The subsequently supplied standalone snippet implements the same core method; the repository version is canonical because it adds validation, Typewell-domain guards, and safer output handling. Parameter bounds and cross-constraints are enforced by `validate_params()`. `tune_gr_match.py` searches only paired wells under `data/train/`, using deterministic well-level cross-validation; it does not read `data/test/` or `test_truth.csv`. Freeze the selected JSON before a single final holdout evaluation. Regression tests are in `tests/test_gr_match.py` and `tests/test_tune_gr_match.py`.

`gr_match_legacy.py` preserves the original unregularized wide-search configuration for historical comparison only. See [the synthetic benchmark note](docs/gr_matching_benchmark.md) for the reported comparison and its evidence limitations.

### Particle filter and missing GR

The experimental particle-filter implementation is in `examples/particle_filter.py`, with nested well-grouped validation in `examples/cv_pf.py`. Validation accepts both paired legacy files and separated `inputs/` + `truth/` bundles. NaN GR is supported only in the hidden/evaluation interval; original missing rows remain missing after causal smoothing, the visible calibration prefix and typewell must be finite, and infinite GR values are rejected. Fully missing evaluation bins skip the GR likelihood update and continue under the motion model.

`smooth=False` is the forward-filter estimate. `smooth=True` uses FFBSi fixed-interval smoothing and is retrospective (non-causal). See [missing-GR policy and tests](docs/particle_filter_missing_gr.md). These are synthetic research experiments, not evidence of field validation.

## Data contract

Generated training horizontal-well files contain `TVT` and synthetic surface targets. Test horizontal-well files omit those targets and expose `TVT_input` only over the known pre-PS interval. `sample_submission.csv` contains post-PS IDs. `test_truth.csv` is local-only evaluation material and must never be committed or supplied to a predictor.

## Reproducibility and limitations

- Seeds are fixed by the generator defaults.
- The generator's geometric relationship is deliberately simple; `lin_top` benefits from that construction by design.
- GR matching uses only GR values and the supplied typewell curve in addition to the baseline inputs.
- A lower synthetic RMSE does not establish real-world performance, stratigraphic correctness, or competition suitability.
- Keep data provenance, configuration, seed, code revision, and evaluation output together when reporting experiments.

## Safety and data policy

Do not commit real well logs, competition data, derived competition data, private data, local predictions, or `test_truth.csv`. The `.gitignore` rules are defensive; inspect `git status --ignored` and the staged diff before any commit.

## License

See [LICENSE](LICENSE).

---

# النسخة العربية

# ROGII Geosteering AI — بيئة بحثية اصطناعية

هيكل بحثي قابل لإعادة الإنتاج لتجربة التنبؤ بالقيمة الرأسية الحقيقية للمسار (**TVT**) باستخدام بيانات **اصطناعية بالكامل**.

> **النطاق والنزاهة:** هذا المستودع مشروع بحثي اصطناعي مستقل. لا يحتوي على بيانات مسابقات، أو بيانات آبار خاصة، أو تسميات مخفية، ولا يتضمن ادعاءات حول الأداء على بيانات ROGII الحقيقية. كما أن مولّد البيانات الاصطناعية لا يثبت التوافق مع مخطط بيانات أي مسابقة خارجية.

## حالة المشروع

- مولّد بيانات اصطناعية: الشيفرة المصدرية متوفرة.
- نموذج هندسي أساسي مستوحى من الفيزياء: الشيفرة المصدرية متوفرة.
- تصحيح المطابقة بين GR وTypewell: الشيفرة المصدرية متوفرة.
- التقييم المحلي والفحوص البنيوية: الشيفرة المصدرية متوفرة.
- التحقق على بيانات حقيقية والتعميم الجيولوجي: **لم يثبتا بعد**.
- قيم RMSE الاصطناعية التاريخية المبلغ عنها: توضيحية، ومقدمة من المستخدم، ولم يُعَد إنتاجها بصورة مستقلة داخل هذا المستودع.

## البدء السريع

يوصى باستخدام Python 3.10 أو إصدار أحدث.

```bash
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows PowerShell: .venv\\Scripts\\Activate.ps1

pip install -r requirements.txt
python examples/generate_synthetic_data.py --out data/
python examples/check_dataset.py data/
python examples/baseline.py --data data/ --method lin_top --out submission_baseline.csv
python examples/tune_gr_match.py --data data/ --out best_params.json --folds 3
python examples/gr_match.py --data data/ --params best_params.json --out submission_gr.csv
python examples/evaluate.py --pred submission_baseline.csv --truth data/test_truth.csv
python examples/evaluate.py --pred submission_gr.csv --truth data/test_truth.csv
pytest -q
```

يقرأ أمر التقييم ملف الحقيقة المحلي بعد إنشاء التنبؤات فقط. ولا يقرأ أي من سكربتي التنبؤ الملف `test_truth.csv`.

تُحفَظ الملفات الاصطناعية التاريخية المرفوعة وحزم التجارب ضمن `data/synthetic_uploads/`. وقد أزيلت نسخ ZIP المتطابقة تماماً من جذر المستودع. توجد لقطات الشاشة في `docs/assets/screenshots/`. راجع `data/synthetic_uploads/MANIFEST.csv` للاطلاع على المسارات الأصلية وبصمات Git blob وأحجام الملفات بالبايت.

## بنية المستودع

```text
.
├── .github/workflows/tests.yml
├── data/                       # بيانات مولّدة محلياً وأرشيفات اصطناعية
├── docs/
│   ├── baseline.md
│   ├── evaluation.md
│   ├── gr_matching_benchmark.md
│   ├── methodology.md
│   └── results.md
├── examples/
│   ├── baseline.py
│   ├── check_dataset.py
│   ├── evaluate.py
│   ├── generate_synthetic_data.py
│   └── gr_match.py
├── src/geosteering/
└── tests/
```

## النماذج

### النموذج الأساسي (Baseline)

- `last_tvt`: يمدد آخر قيمة TVT مرصودة إلى الأمام.
- `flat_top`: يفترض استمرار سطح الطبقة المستنتج بشكل أفقي.
- `lin_top`: يستقرئ ارتفاع السطح المستنتج خطياً اعتماداً على آخر العينات المعروفة.

### مطابقة GR

يبدأ `gr_match.py` من تنبؤ `lin_top`، ثم يبحث عن إزاحات محلية في TVT تقلل الاختلاف بين GR المقاس على البئر الأفقي ومنحنى GR مُنعّم للبئر المرجعي (Typewell). ويضيف عقوبة للإزاحات الكبيرة، ثم يطبق مرشحاً وسيطاً ويستوفي الإزاحات.

هذه طريقة استدلالية وليست عملية عكس جيولوجي معايرة. يطبق المقتطف المستقل الذي قُدّم لاحقاً الفكرة الأساسية نفسها؛ لكن نسخة المستودع هي المرجع المعتمد لأنها تضيف التحقق من المدخلات، وحواجز نطاق Typewell، ومعالجة أكثر أماناً للمخرجات.

تُفرض حدود المعاملات والقيود المتبادلة بينها بواسطة `validate_params()`. يبحث `tune_gr_match.py` في الآبار المقترنة ضمن `data/train/` فقط، باستخدام تحقق متقاطع حتمي على مستوى البئر؛ ولا يقرأ `data/test/` أو `test_truth.csv`. يجب تثبيت ملف JSON للمعاملات المختارة قبل إجراء تقييم نهائي واحد على مجموعة الحجز.

اختبارات الانحدار موجودة في `tests/test_gr_match.py` و`tests/test_tune_gr_match.py`.

تحافظ `gr_match_legacy.py` على إعداد البحث الواسع الأصلي غير المقيّد لأغراض المقارنة التاريخية فقط. راجع [مذكرة المقارنة الاصطناعية](docs/gr_matching_benchmark.md) لمعرفة المقارنة المبلغ عنها وحدود الأدلة التي تستند إليها.

### مرشح الجسيمات والتعامل مع GR المفقود

التنفيذ التجريبي لمرشح الجسيمات موجود في `examples/particle_filter.py`، مع تحقق متداخل ومجمّع حسب البئر في `examples/cv_pf.py`. يدعم التحقق كلاً من ملفات الآبار المقترنة بالتنسيق السابق وحزم البيانات المفصولة إلى `inputs/` و`truth/`.

يُسمح بقيم GR المفقودة (NaN) في منطقة التقييم/الجزء المخفي فقط. تبقى الصفوف الأصلية المفقودة مفقودة بعد التنعيم السببي، ويجب أن تكون بادئة المعايرة المرئية وبيانات Typewell finite، كما تُرفض قيم GR اللانهائية. عند فقدان GR بالكامل في نافذة تقييم، يُتخطى تحديث دالة الترجيح المعتمد على GR ويستمر المرشح وفق نموذج الحركة.

يمثل `smooth=False` تقدير المرشح الأمامي. أما `smooth=True` فيستخدم تنعيم FFBSi على فترة ثابتة، ولذلك فهو تقدير استعادي غير سببي. راجع [سياسة GR المفقود والاختبارات](docs/particle_filter_missing_gr.md). هذه تجارب بحثية اصطناعية وليست دليلاً على التحقق الميداني.

## عقد البيانات

تحتوي ملفات الآبار الأفقية التدريبية المولّدة على `TVT` وأهداف سطحية اصطناعية. أما ملفات الآبار الأفقية للاختبار فتحذف تلك الأهداف، ولا تعرض `TVT_input` إلا ضمن الجزء المعروف قبل نقطة التنبؤ (PS).

يحتوي `sample_submission.csv` على معرّفات الجزء اللاحق لنقطة التنبؤ. ويُعد `test_truth.csv` ملف تقييم محلياً فقط؛ ويجب عدم رفعه إلى المستودع أو تمريره إلى أي نموذج تنبؤ.

## قابلية إعادة الإنتاج والقيود

- تُثبّت البذور الافتراضية في مولّد البيانات.
- العلاقة الهندسية التي يستخدمها المولّد مبسطة عمداً؛ ولذلك يستفيد `lin_top` من طريقة البناء هذه بحكم التصميم.
- تستخدم مطابقة GR قيم GR ومنحنى Typewell المقدم، بالإضافة إلى مدخلات النموذج الأساسي فقط.
- انخفاض RMSE على البيانات الاصطناعية لا يثبت الأداء في العالم الحقيقي، أو صحة التفسير الطباقي، أو الملاءمة لأي مسابقة.
- عند الإبلاغ عن التجارب، احتفظ بمصدر البيانات وإعدادات التجربة والبذرة وإصدار الشيفرة ومخرجات التقييم معاً.

## السلامة وسياسة البيانات

يُمنع رفع سجلات الآبار الحقيقية، أو بيانات المسابقات، أو البيانات المشتقة منها، أو البيانات الخاصة، أو التنبؤات المحلية، أو ملف `test_truth.csv` إلى المستودع.

قواعد `.gitignore` احترازية فقط؛ لذلك افحص ناتج `git status --ignored` والفرق المرحلي (staged diff) قبل أي عملية commit.

## الترخيص

راجع ملف [LICENSE](LICENSE).
