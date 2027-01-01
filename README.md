# ROGII Geosteering AI — Synthetic Research Harness
# ROGII Geosteering AI — بيئة بحثية اصطناعية

A reproducible, research-oriented scaffold for experimenting with wellbore TVT prediction using **fully synthetic data**.

هيكل بحثي قابل لإعادة الإنتاج لتجربة التنبؤ بالقيمة الرأسية الحقيقية للمسار (**TVT**) باستخدام بيانات **اصطناعية بالكامل**.

> **Scope and integrity:** This repository is a standalone synthetic research project. It does not contain competition datasets, private well data, hidden labels, or claims of performance on real ROGII data. The synthetic generator is not evidence of compatibility with any external competition schema.

> **النطاق والنزاهة:** هذا المستودع مشروع بحثي اصطناعي مستقل. لا يحتوي على بيانات مسابقات أو بيانات آبار خاصة أو تسميات مخفية، ولا يدّعي تحقيق أداء على بيانات ROGII الحقيقية. كما أن مولّد البيانات الاصطناعية لا يثبت التوافق مع مخطط بيانات أي مسابقة خارجية.

## Project status | حالة المشروع

- Synthetic data generator: source included.
- Physics-inspired geometric baseline: source included.
- GR/typewell matching correction: source included.
- Particle-filter experiment and well-grouped validation: source included.
- Spatial dip-transfer baseline with a spatially correlated multi-well synthetic generator and leave-one-well-out evaluation: source included.
- Local evaluation and structural checks: source included.
- Real-data validation and geological generalization: **not established**.
- Reported historical synthetic RMSE values: illustrative, user-provided and not independently reproduced in this repository.

- مولّد البيانات الاصطناعية: الشيفرة المصدرية متوفرة.
- نموذج هندسي أساسي مستوحى من الفيزياء: الشيفرة المصدرية متوفرة.
- تصحيح المطابقة بين GR وTypewell: الشيفرة المصدرية متوفرة.
- تجربة مرشح الجسيمات والتحقق المجمّع حسب البئر: الشيفرة المصدرية متوفرة.
- نموذج نقل الميل المكاني مع مولّد غير خطي واختبارات LOOW وضوابط بلا ضوضاء: الشيفرة المصدرية متوفرة.
- التقييم المحلي والفحوص البنيوية: الشيفرة المصدرية متوفرة.
- التحقق على بيانات حقيقية والتعميم الجيولوجي: **لم يثبتا بعد**.
- قيم RMSE الاصطناعية التاريخية: توضيحية ومقدمة من المستخدم، ولم يُعَد إنتاجها بصورة مستقلة في هذا المستودع.

## Quick start | البدء السريع

Python 3.10+ is recommended.

يوصى باستخدام Python 3.10 أو إصدار أحدث.

```bash
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows PowerShell: .venv\\Scripts\\Activate.ps1

pip install -r requirements.txt
pip install -e .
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

لا يقرأ أمر التقييم ملف الحقيقة المحلي إلا بعد إنشاء التنبؤات. ولا يقرأ أي من سكربتي التنبؤ الملف `test_truth.csv`.

Historical synthetic uploads and experiment bundles are preserved under `data/synthetic_uploads/`; exact duplicate root ZIP copies were removed. Browser screenshots are under `docs/assets/screenshots/`. See `data/synthetic_uploads/MANIFEST.csv` for original paths, Git blob hashes, and byte sizes.

تُحفَظ الملفات الاصطناعية التاريخية وحزم التجارب ضمن `data/synthetic_uploads/`، وقد أزيلت نسخ ZIP المتطابقة تماماً من جذر المستودع. توجد لقطات الشاشة في `docs/assets/screenshots/`. راجع `data/synthetic_uploads/MANIFEST.csv` للمسارات الأصلية وبصمات Git blob وأحجام الملفات.

## Repository layout | بنية المستودع

```text
.
├── .github/workflows/tests.yml
├── CITATION.cff
├── CHANGELOG.md
├── LICENSE
├── README.md
├── data/
│   ├── README_data.md
│   └── synthetic_uploads/
├── docs/
│   ├── assets/screenshots/
│   ├── baseline.md
│   ├── evaluation.md
│   ├── gr_matching_benchmark.md
│   ├── methodology.md
│   ├── particle_filter_missing_gr.md
│   ├── spatial_dip.md
│   └── results.md
├── examples/
│   ├── baseline.py
│   ├── check_dataset.py
│   ├── cv_pf.py
│   ├── cv_spatial_dip.py
│   ├── evaluate.py
│   ├── generate_synthetic_data.py
│   ├── generate_spatial_synthetic.py
│   ├── gr_match.py
│   ├── gr_match_legacy.py
│   ├── particle_filter.py (backward-compatible import shim)
│   └── tune_gr_match.py
├── src/geosteering/
└── tests/
```

The `data/` directory contains locally generated data; local CSV datasets and truth files are ignored by Git.

يحتوي المجلد `data/` على البيانات المولّدة محلياً؛ وتُستثنى مجموعات CSV المحلية وملفات الحقيقة من Git.

## Small sample dataset | عينة بيانات صغيرة

A ready-to-run synthetic fixture is available in [`examples/sample_data/`](examples/sample_data/README.md): one training well, one test well, paired Typewells, and a 30-row sample submission. It contains 50 horizontal-well rows per well; only the first 20 test rows expose `TVT_input`. The local truth labels are generated on demand and ignored by Git.

تتوفر عينة اصطناعية جاهزة للتشغيل في [`examples/sample_data/`](examples/sample_data/README.md): بئر تدريب واحد، وبئر اختبار واحد، وملفا Typewell، وملف تسليم تجريبي من 30 صفاً. تحتوي بيانات كل بئر أفقي على 50 صفاً؛ ولا تعرض بيانات الاختبار `TVT_input` إلا في أول 20 صفاً. تُنشأ التسميات الحقيقية محلياً عند الطلب وتُستثنى من Git.

From the repository root, recreate and validate the sample:

من جذر المستودع، أعد إنشاء العينة والتحقق منها:

```bash
python examples/generate_synthetic_data.py --out examples/sample_data --n-train 1 --n-test 1 --rows 50 --ps-ratio 0.4
python examples/check_dataset.py examples/sample_data --n-train 1 --n-test 1 --rows 50 --ps-ratio 0.4
python examples/baseline.py --data examples/sample_data --method lin_top --out /tmp/sample_baseline.csv
python examples/gr_match.py --data examples/sample_data --out /tmp/sample_gr.csv
python examples/evaluate.py --pred /tmp/sample_baseline.csv --truth examples/sample_data/test_truth.csv
```

See the sample-data README for the GR-matching evaluation command and the data contract. This fixture is for smoke tests and workflow demonstration, not for scientific performance claims.

راجع ملف README الخاص بالعينة لمعرفة أمر تقييم مطابقة GR وعقد البيانات. هذه العينة لاختبارات التشغيل السريع وشرح سير العمل، وليست لإثبات الأداء العلمي.

## Models | النماذج

### Baseline | النموذج الأساسي

- `last_tvt`: carries forward the last observed TVT.
- `flat_top`: assumes the inferred top surface remains flat.
- `lin_top`: linearly extrapolates inferred top elevation over the last known samples.

- `last_tvt`: يمدد آخر قيمة TVT مرصودة إلى الأمام.
- `flat_top`: يفترض استمرار سطح الطبقة المستنتج بشكل أفقي.
- `lin_top`: يستقرئ ارتفاع السطح المستنتج خطياً اعتماداً على آخر العينات المعروفة.

### GR matching | مطابقة GR

`gr_match.py` starts from `lin_top`, searches local TVT shifts that reduce the mismatch between horizontal-well GR and a smoothed typewell GR curve, penalizes large shifts, then median-filters and interpolates offsets. This is a heuristic, not a calibrated geological inversion. The repository version is canonical because it adds validation, Typewell-domain guards, and safer output handling. Parameter bounds and cross-constraints are enforced by `validate_params()`. `tune_gr_match.py` searches only paired wells under `data/train/`, using deterministic well-level cross-validation; it does not read `data/test/` or `test_truth.csv`. Freeze the selected JSON before a single final holdout evaluation. Regression tests are in `tests/test_gr_match.py` and `tests/test_tune_gr_match.py`.

يبدأ `gr_match.py` من تنبؤ `lin_top`، ثم يبحث عن إزاحات محلية في TVT تقلل الاختلاف بين GR المقاس على البئر الأفقي ومنحنى GR مُنعّم للبئر المرجعي (Typewell). ويعاقب الإزاحات الكبيرة، ثم يطبق مرشحاً وسيطاً ويستوفي الإزاحات. هذه طريقة استدلالية وليست عملية عكس جيولوجي معايرة. نسخة المستودع هي المرجع المعتمد لأنها تضيف التحقق من المدخلات وحواجز نطاق Typewell ومعالجة أكثر أماناً للمخرجات. تفرض الدالة `validate_params()` حدود المعاملات والقيود المتبادلة بينها. يبحث `tune_gr_match.py` في الآبار المقترنة ضمن `data/train/` فقط، باستخدام تحقق متقاطع حتمي على مستوى البئر؛ ولا يقرأ `data/test/` أو `test_truth.csv`. يجب تثبيت ملف JSON للمعاملات المختارة قبل إجراء تقييم نهائي واحد على مجموعة الحجز. توجد اختبارات الانحدار في `tests/test_gr_match.py` و`tests/test_tune_gr_match.py`.

`gr_match_legacy.py` preserves the original unregularized wide-search configuration for historical comparison only. See [the synthetic benchmark note](docs/gr_matching_benchmark.md) for the reported comparison and its evidence limitations.

يحافظ `gr_match_legacy.py` على إعداد البحث الواسع الأصلي غير المقيّد لأغراض المقارنة التاريخية فقط. راجع [مذكرة المقارنة الاصطناعية](docs/gr_matching_benchmark.md) للاطلاع على المقارنة المبلغ عنها وحدود أدلتها.

### Spatial dip transfer | نقل الميل مكانياً

The spatial dip-transfer baseline is exposed as `geosteering.predict_spatial_dip`. Its synthetic generator defaults to a nonlinear regional dip field and supports zero-noise controls; the LOOW runner uses the same `k` for `lin_top` and spatial estimates. It estimates neighbor-well TopZ-vs-MD slopes using inverse-distance weights. Run `python examples/cv_spatial_dip.py` for leave-one-well-out evaluation on a spatially correlated synthetic field; held-out post-PS truth is kept out of predictor inputs. See [spatial dip methodology](docs/spatial_dip.md). This model is a synthetic proof-of-function only, not a validated geological predictor.

### Experimental vector-gradient transfer | نقل التدرج المتجهي التجريبي

The separate experimental API `geosteering.predict_spatial_gradient` estimates a local 2-D gradient of `TopZ = TVT + Z` from nearby training-well observations, then integrates its projection along the target well's known X/Y path. Its dedicated synthetic generator uses one shared 2-D surface and varied well azimuths; evaluation holds out 2×2 spatial blocks and compares against `lin_top` and raw-slope IDW. See [vector-gradient methodology and results](docs/spatial_gradient.md). The positive results are specific to the synthetic generator and do not establish field performance or ROGII compatibility.

تقدّر الواجهة التجريبية المنفصلة `geosteering.predict_spatial_gradient` تدرجاً ثنائياً محلياً لـ `TopZ = TVT + Z` من قياسات الآبار التدريبية المجاورة، ثم تدمج إسقاطه على مسار X/Y المعروف للبئر الهدف. يستخدم مولّدها الاصطناعي سطحاً ثنائياً مشتركاً وسموت آبار مختلفة؛ ويحجز التقييم كتلًا مكانية 2×2 ويقارنها مع `lin_top` وIDW للميل الخام. راجع [منهجية التدرج المتجهي ونتائجه](docs/spatial_gradient.md). النتائج الإيجابية خاصة بالمولّد الاصطناعي ولا تثبت الأداء الميداني أو التوافق مع ROGII.

Run the spatial-blocked experiment:

تشغيل التجربة ذات الحجب المكاني:

```bash
python examples/cv_vector_gradient.py --n-wells 16 --rows 500 --seed 2027 --k 100 --n-local 1000 --field-mode nonlinear --measurement-noise 0.2
```

The reusable particle-filter implementation is in `src/geosteering/models/particle_filter.py` and is exposed as `geosteering.models.pf_well` / `geosteering.pf_well`. `examples/particle_filter.py` remains a backward-compatible import shim. Nested well-grouped validation is in `examples/cv_pf.py`. Validation accepts both paired legacy files and separated `inputs/` + `truth/` bundles. NaN GR is supported only in the hidden/evaluation interval; original missing rows remain missing after causal smoothing, the visible calibration prefix and typewell must be finite, and infinite GR values are rejected. Fully missing evaluation bins skip the GR likelihood update and continue under the motion model.

يتوفر نموذج نقل الميل المكاني عبر `geosteering.predict_spatial_dip`. ويستخدم مولّد البيانات حقلاً مكانياً غير خطي افتراضياً، مع اختبارات لضوضاء الميل وحالة بلا ضوضاء. ويقدّر النموذج ميول TopZ بالنسبة إلى MD في الآبار المجاورة باستخدام أوزان عكسية للمسافة. شغّل `python examples/cv_spatial_dip.py` لتنفيذ تحقق ترك بئر واحد خارج التدريب على حقل اصطناعي ذي ترابط مكاني؛ وتظل حقيقة ما بعد PS للبئر المحجوز خارج مدخلات التنبؤ. راجع [منهجية الميل المكاني](docs/spatial_dip.md). هذا النموذج إثبات وظيفي اصطناعي فقط، وليس نموذجاً جيولوجياً تم التحقق منه.

التنفيذ القابل لإعادة الاستخدام لمرشح الجسيمات موجود في `src/geosteering/models/particle_filter.py`، وتتوفر واجهته عبر `geosteering.models.pf_well` و`geosteering.pf_well`. بقي `examples/particle_filter.py` كواجهة استيراد للتوافق مع المسارات القديمة، بينما يوجد التحقق المتداخل والمجمّع حسب البئر في `examples/cv_pf.py`. يدعم التحقق ملفات الآبار المقترنة بالتنسيق السابق، وكذلك حزم البيانات المفصولة إلى `inputs/` و`truth/`. يُسمح بقيم GR المفقودة (NaN) في منطقة التقييم/الجزء المخفي فقط. تبقى الصفوف الأصلية المفقودة مفقودة بعد التنعيم السببي، ويجب أن تكون بادئة المعايرة المرئية وبيانات Typewell منتهية عددياً، كما تُرفض قيم GR اللانهائية. عند فقدان GR بالكامل في نافذة تقييم، يُتخطى تحديث الترجيح المعتمد على GR ويستمر المرشح وفق نموذج الحركة.

`smooth=False` is the forward-filter estimate. `smooth=True` uses FFBSi fixed-interval smoothing and is retrospective (non-causal). See [missing-GR policy and tests](docs/particle_filter_missing_gr.md). These are synthetic research experiments, not evidence of field validation.

يمثل `smooth=False` تقدير المرشح الأمامي. أما `smooth=True` فيستخدم تنعيم FFBSi على فترة ثابتة، ولذلك فهو تقدير استعادي غير سببي. راجع [سياسة GR المفقود والاختبارات](docs/particle_filter_missing_gr.md). هذه تجارب بحثية اصطناعية وليست دليلاً على التحقق الميداني.

## Data contract | عقد البيانات

Generated training horizontal-well files contain `TVT` and synthetic surface targets. Test horizontal-well files omit those targets and expose `TVT_input` only over the known pre-PS interval. `sample_submission.csv` contains post-PS IDs. `test_truth.csv` is local-only evaluation material and must never be committed or supplied to a predictor.

تحتوي ملفات الآبار الأفقية التدريبية المولّدة على `TVT` وأهداف سطحية اصطناعية. أما ملفات الاختبار فتحذف تلك الأهداف، ولا تعرض `TVT_input` إلا ضمن الجزء المعروف قبل نقطة التنبؤ (PS). يحتوي `sample_submission.csv` على معرّفات الجزء اللاحق لنقطة التنبؤ. ويُعد `test_truth.csv` ملف تقييم محلياً فقط؛ ويجب عدم رفعه إلى المستودع أو تمريره إلى أي نموذج تنبؤ.

## Reproducibility and limitations | قابلية إعادة الإنتاج والقيود

- Seeds are fixed by the generator defaults.
- The generator's geometric relationship is deliberately simple; `lin_top` benefits from that construction by design.
- GR matching uses only GR values and the supplied typewell curve in addition to the baseline inputs.
- A lower synthetic RMSE does not establish real-world performance, stratigraphic correctness, or competition suitability.
- Keep data provenance, configuration, seed, code revision, and evaluation output together when reporting experiments.

- تُثبّت البذور الافتراضية في مولّد البيانات.
- العلاقة الهندسية التي يستخدمها المولّد مبسطة عمداً؛ ولذلك يستفيد `lin_top` من طريقة البناء هذه بحكم التصميم.
- تستخدم مطابقة GR قيم GR ومنحنى Typewell المقدم، بالإضافة إلى مدخلات النموذج الأساسي فقط.
- انخفاض RMSE على البيانات الاصطناعية لا يثبت الأداء في العالم الحقيقي أو صحة التفسير الطباقي أو الملاءمة لأي مسابقة.
- عند الإبلاغ عن التجارب، احتفظ بمصدر البيانات وإعدادات التجربة والبذرة وإصدار الشيفرة ومخرجات التقييم معاً.

## Safety and data policy | السلامة وسياسة البيانات

Do not commit real well logs, competition data, derived competition data, private data, local predictions, or `test_truth.csv`. The `.gitignore` rules are defensive; inspect `git status --ignored` and the staged diff before any commit.

يُمنع رفع سجلات الآبار الحقيقية أو بيانات المسابقات أو البيانات المشتقة منها أو البيانات الخاصة أو التنبؤات المحلية أو ملف `test_truth.csv`. قواعد `.gitignore` احترازية فقط؛ لذلك افحص ناتج `git status --ignored` والفرق المرحلي (staged diff) قبل أي عملية commit.

## Citation | الاستشهاد

Citation metadata is provided in [CITATION.cff](CITATION.cff). Please cite the software if it contributes to published research.

تتوفر بيانات الاستشهاد في [CITATION.cff](CITATION.cff). يرجى الاستشهاد بالبرنامج إذا أسهم في بحث منشور.

## Changelog | سجل التغييرات

See [CHANGELOG.md](CHANGELOG.md) for repository changes and evidence limitations.

راجع [CHANGELOG.md](CHANGELOG.md) للاطلاع على تغييرات المستودع وحدود الأدلة.

## License | الترخيص

See [LICENSE](LICENSE).

راجع ملف [LICENSE](LICENSE).
