# Synthetic benchmark: lin_top vs. GR matching | معيار اصطناعي: مقارنة lin_top بمطابقة GR

## Executive summary | الملخص التنفيذي

A project update supplied the following 20-test-well / 6,000-post-PS-row comparison. The figures are recorded as **user-reported and not independently reproduced** in this repository. They are useful as a hypothesis and historical experiment record, not as a verified benchmark or a claim about real wells.

قدم تحديث للمشروع المقارنة التالية على 20 بئر اختبار و6,000 صف بعد PS. وقد سُجلت الأرقام على أنها **مبلغ عنها من المستخدم ولم يُعَد إنتاجها بصورة مستقلة** في هذا المستودع. وهي مفيدة بوصفها فرضية وسجلاً لتجربة تاريخية، لا معيار أداء مثبتاً ولا ادعاءً بشأن الآبار الحقيقية.

| Model / النموذج | Reported overall RMSE / RMSE الإجمالي المبلغ عنه | Reported median per-well RMSE / وسيط RMSE لكل بئر المبلغ عنه | Reported worst-well RMSE / RMSE أسوأ بئر المبلغ عنه |
|---|---:|---:|---:|
| last_tvt | 14.58 | 13.16 | 24.32 |
| lin_top | 5.79 | 5.38 | 8.12 |
| Legacy GR matching (window 30, search ±40) / مطابقة GR القديمة (نافذة 30، بحث ±40) | 12.41 | 5.62 | 26.18 |
| Regularized GR matching (window 60, search ±12, shift penalty) / مطابقة GR المنتظمة (نافذة 60، بحث ±12، عقوبة الإزاحة) | 2.66 | 0.91 | 7.84 |

The supplied comparison says regularized GR matching outperformed lin_top on 18 of 20 wells. Per-well predictions, truth files, exact seeds, parameter JSON, and run logs have not yet been independently checked, so this count and all metrics remain unverified.

تفيد المقارنة المقدمة بأن مطابقة GR المنتظمة تفوقت على lin_top في 18 بئراً من أصل 20. ولم تُفحص بصورة مستقلة حتى الآن تنبؤات كل بئر أو ملفات الحقيقة أو البذور الدقيقة أو ملفات JSON للمعاملات أو سجلات التشغيل؛ لذلك يظل هذا العدد وجميع المقاييس غير متحقق منها.

## Interpretation | التفسير

The GR matcher is a **residual correction on top of lin_top**, not an independent replacement. It starts with the geometric prediction and estimates local TVT offsets by matching horizontal-well GR against the paired typewell GR.

تُعد مطابقة GR **تصحيحاً للبواقي فوق تنبؤ lin_top**، وليست بديلاً مستقلاً عنه. فهي تبدأ بالتنبؤ الهندسي ثم تقدّر إزاحات TVT المحلية عبر مطابقة GR للبئر الأفقي مع GR للبئر المرجعي المقترن.

The first, unregularized configuration used a short window and a wide search interval. On a periodic synthetic GR signal, multiple shifts can produce similar local matches. This can cause cycle slips: a locally plausible match may correspond to the wrong oscillation. A wider search increases the number of competing aliases.

استخدم الإعداد الأول غير المنتظم نافذة قصيرة ونطاق بحث واسعاً. وفي إشارة GR اصطناعية دورية، قد تنتج إزاحات متعددة تطابقات محلية متشابهة. وقد يؤدي ذلك إلى انزلاق الدورات (cycle slips)، حيث قد يقابل التطابق المقبول محلياً تذبذباً غير صحيح. كما يزيد نطاق البحث الأوسع عدد الحلول البديلة المتنافسة.

The later configuration narrows the search around the lin_top estimate, increases the matching window, and adds a quadratic penalty on the shift:

يضيّق الإعداد اللاحق نطاق البحث حول تقدير lin_top، ويزيد نافذة المطابقة، ويضيف عقوبة تربيعية على الإزاحة:

\[
J(d) = \operatorname{MSE}_{GR}(d) + \lambda d^2
\]

This regularization expresses a prior preference for smaller corrections. It does not guarantee correctness; its value must be selected without using the final evaluation wells.

يمثل هذا الانتظام تفضيلاً مسبقاً للإزاحات الأصغر. لكنه لا يضمن صحة النتيجة؛ ويجب اختيار قيمته دون استخدام آبار التقييم النهائية.

## Synthetic-data bias and limitations | تحيز البيانات الاصطناعية والقيود

1. **Generator coupling:** synthetic horizontal-well GR is sampled from the same typewell GR curve used by the matcher, with comparatively small added noise. This gives GR matching a favorable signal relationship that may not hold in field data.
   **الاقتران مع المولّد:** تُؤخذ قيم GR الاصطناعية للبئر الأفقي من منحنى GR نفسه للبئر المرجعي الذي تستخدمه أداة المطابقة، مع ضوضاء مضافة صغيرة نسبياً. وهذا يمنح مطابقة GR علاقة إشارية مواتية قد لا تتوفر في البيانات الحقلية.
2. **Baseline coupling:** the generator includes a smooth, approximately linear dip component, which structurally benefits lin_top.
   **الاقتران مع خط الأساس:** يتضمن المولّد مكوّناً ناعماً للميل، خطياً تقريباً، ما يمنح lin_top أفضلية بنيوية.
3. **Parameter-selection leakage:** the supplied account states that the tuned parameters were selected after observing these 20 test wells. Consequently, the 2.66 RMSE is a development-set result, not an unbiased holdout estimate.
   **تسرب اختيار المعاملات:** يذكر الوصف المقدم أن المعاملات المضبوطة اختيرت بعد الاطلاع على آبار الاختبار العشرين. وبناءً عليه، فإن RMSE البالغ 2.66 هو نتيجة على مجموعة تطوير، وليس تقديراً غير متحيز لمجموعة اختبار محجوزة.
4. **Small synthetic sample:** 20 wells are more informative than the default two, but still do not establish robust generalization across geological settings.
   **صغر العينة الاصطناعية:** توفر 20 بئراً معلومات أكثر من العدد الافتراضي البالغ بئرين، لكنها لا تثبت تعميماً متيناً عبر البيئات الجيولوجية.
5. **No real-data claim:** these results do not establish field performance, geological correctness, or compatibility with any competition data schema.
   **عدم وجود ادعاء بشأن البيانات الحقيقية:** لا تثبت هذه النتائج الأداء الحقلي أو الصحة الجيولوجية أو التوافق مع مخطط بيانات أي مسابقة.

## Review of the subsequently supplied implementation | مراجعة التنفيذ المقدم لاحقاً

The supplied standalone snippet uses the same core method and default settings as `examples/gr_match.py`: `lin_top` initialization, overlapping local windows, GR MSE plus a quadratic shift penalty, median filtering, and interpolation of the offset curve. It is therefore **not a distinct model variant** and does not warrant a duplicate production script. The repository implementation is the canonical, hardened form: it adds parameter and input validation, finite-value checks, explicit Typewell-domain guards (avoiding silent endpoint clamping by `np.interp`), output-directory creation, and optional JSON parameters.

يستخدم المقتطف المستقل المقدم الطريقة الأساسية والإعدادات الافتراضية نفسها الموجودة في `examples/gr_match.py`: التهيئة باستخدام `lin_top`، والنوافذ المحلية المتداخلة، ومجموع متوسط مربع خطأ GR وعقوبة تربيعية للإزاحة، والترشيح الوسيط، واستيفاء منحنى الإزاحة. لذلك فهو **ليس إصداراً مختلفاً من النموذج** ولا يبرر إنشاء سكربت إنتاج مكرر. أما تنفيذ المستودع فهو النسخة المرجعية المعززة بالضوابط؛ إذ يضيف التحقق من المعاملات والمدخلات، وفحوص القيم المنتهية، وحواجز صريحة لنطاق Typewell (لتجنب تثبيت القيم بصمت عند النهايات بواسطة `np.interp`)، وإنشاء مجلد المخرجات، ودعم معاملات JSON الاختيارية.

Regression coverage has been added in `tests/test_gr_match.py` for finite predictions, index preservation, invalid parameters, non-monotonic Typewell TVT, and non-finite prediction-interval GR. These tests have not yet been executed; their passing status is not claimed.

أُضيفت تغطية لاختبارات الانحدار في `tests/test_gr_match.py` للتحقق من التنبؤات المنتهية عددياً، والحفاظ على الفهارس، والمعاملات غير الصالحة، وعدم رتابة TVT في Typewell، وقيم GR غير المنتهية ضمن فترة التنبؤ. لم تُنفذ هذه الاختبارات بعد؛ لذلك لا ندّعي نجاحها.

## Implementations | التطبيقات

- `examples/baseline.py`: reference methods, including `lin_top`.
  `examples/baseline.py`: الطرق المرجعية، بما فيها `lin_top`.
- `examples/gr_match_legacy.py`: retained wide-search, unregularized GR-matching reference (window 30, search ±40).
  `examples/gr_match_legacy.py`: نسخة مرجعية محفوظة لمطابقة GR غير المنتظمة ذات البحث الواسع (نافذة 30، بحث ±40).
- `examples/gr_match.py`: current regularized GR-matching implementation (defaults: window 60, search ±12, step 0.5, smoothing 5, lambda 0.05).
  `examples/gr_match.py`: التنفيذ الحالي لمطابقة GR المنتظمة (الإعدادات الافتراضية: نافذة 60، بحث ±12، خطوة 0.5، تنعيم 5، وlambda بقيمة 0.05).

The legacy implementation is retained for historical comparison only. Use the regularized implementation for current experiments, but do not call it superior until reproduced under a leakage-safe protocol.

يُحتفظ بالتنفيذ القديم للمقارنة التاريخية فقط. استخدم التنفيذ المنتظم في التجارب الحالية، لكن لا تصفه بأنه أفضل قبل إعادة إنتاج النتائج وفق بروتوكول يمنع تسرب البيانات.

## Train-only hyperparameter tuning | ضبط المعاملات باستخدام بيانات التدريب فقط

`examples/tune_gr_match.py` performs a grid search using only paired files under `data/train/`. It partitions complete wells into deterministic shuffled folds (fixed seed 42), scores the hidden post-PS portion using the training `TVT` targets, and ranks candidates by mean fold RMSE. The test directory and `test_truth.csv` are not loaded by the tuner. Candidate bounds and cross-constraints are shared with the production predictor through `validate_params()` in `examples/gr_match.py`.

ينفذ `examples/tune_gr_match.py` بحثاً شبكياً باستخدام الملفات المقترنة الموجودة ضمن `data/train/` فقط. ويقسم الآبار الكاملة إلى طيات عشوائية حتمية (بذرة ثابتة 42)، ويقيّم الجزء المخفي بعد PS باستخدام أهداف `TVT` التدريبية، ثم يرتب المرشحين حسب متوسط RMSE للطيات. ولا يحمّل أداة الضبط مجلد الاختبار أو `test_truth.csv`. وتُشارك حدود المرشحين والقيود المتبادلة مع متنبئ الإنتاج عبر `validate_params()` في `examples/gr_match.py`.

Run | التشغيل:

```bash
python examples/tune_gr_match.py --data data/ --out outputs/best_params.json --folds 3
python examples/gr_match.py --data data/ --params outputs/best_params.json --out outputs/submission_gr.csv
```

The tuner chooses the most regularized candidate within 5% of the best mean CV RMSE, prioritizing larger `lam`, then larger `smooth`, then smaller `search`. The search grid currently varies `win`, `search`, `lam`, and `smooth`; `step` remains at the production default of 0.5. The CV estimate is a development estimate, not a final holdout score. Freeze code and parameters before evaluating any untouched holdout once. The tuner has been added to the repository, but its execution and resulting metrics have not yet been independently verified.

تختار أداة الضبط المرشح الأكثر انتظاماً ضمن نطاق 5% من أفضل متوسط RMSE للتحقق المتقاطع، مع إعطاء الأولوية لقيمة `lam` الأكبر، ثم `smooth` الأكبر، ثم `search` الأصغر. وتغيّر شبكة البحث حالياً المعاملات `win` و`search` و`lam` و`smooth`، بينما تبقى `step` عند القيمة الافتراضية للإنتاج وهي 0.5. ويُعد تقدير CV تقديراً على مجموعة التطوير، وليس نتيجة نهائية لمجموعة اختبار محجوزة. يجب تثبيت الشيفرة والمعاملات قبل تقييم أي مجموعة اختبار لم تُستخدم سابقاً، وذلك مرة واحدة. أُضيفت أداة الضبط إلى المستودع، لكن لم يُتحقق بصورة مستقلة من تشغيلها أو المقاييس الناتجة عنها.

## Reproduction protocol | بروتوكول إعادة الإنتاج

Use a fixed, versioned synthetic dataset and keep the final evaluation wells untouched during parameter selection.

استخدم مجموعة بيانات اصطناعية ثابتة وذات إصدار محدد، واترك آبار التقييم النهائية دون استخدام أثناء اختيار المعاملات.

1. Generate a development set and a separate holdout set with recorded seeds and generator arguments.
   أنشئ مجموعة تطوير ومجموعة اختبار محجوزة منفصلة، مع تسجيل البذور ومعاملات المولّد.
2. Tune parameters only through well-level cross-validation on development wells. Do not split rows from the same well across folds.
   اضبط المعاملات باستخدام التحقق المتقاطع على مستوى الآبار ضمن آبار التطوير فقط. لا توزع صفوف البئر نفسه على طيات مختلفة.
3. Freeze the parameter JSON and code revision before running the holdout.
   ثبّت ملف JSON للمعاملات وإصدار الشيفرة قبل تشغيل التقييم المحجوز.
4. Generate predictions with `lin_top`, `gr_match_legacy.py`, and `gr_match.py`. Prediction scripts must not read `test_truth.csv`.
   أنشئ التنبؤات باستخدام `lin_top` و`gr_match_legacy.py` و`gr_match.py`. ويجب ألا تقرأ سكربتات التنبؤ `test_truth.csv`.
5. Evaluate all prediction files against the same truth file using `examples/evaluate.py`.
   قيّم جميع ملفات التنبؤ مقابل ملف الحقيقة نفسه باستخدام `examples/evaluate.py`.
6. Record overall RMSE, median and worst per-well RMSE, per-well results, seed list, data-generation configuration, parameter JSON, command lines, code commit, and artifact hashes.
   سجّل RMSE الإجمالي، ووسيط وأسوأ RMSE لكل بئر، ونتائج كل بئر، وقائمة البذور، وإعدادات توليد البيانات، وملف JSON للمعاملات، وأوامر التشغيل، ومعرّف commit للشيفرة، وبصمات الملفات الناتجة.

Example commands (run from the repository root) | أوامر مثال (تُشغّل من جذر المستودع):

```bash
python examples/generate_synthetic_data.py --out data/ --n-train 20 --n-test 20 --rows 500 --ps-ratio 0.4
python examples/baseline.py --data data/ --method lin_top --out outputs/sub_lin_top.csv
python examples/gr_match_legacy.py --data data/ --out outputs/sub_gr_legacy.csv
python examples/gr_match.py --data data/ --out outputs/sub_gr_regularized.csv
python examples/evaluate.py --pred outputs/sub_lin_top.csv --truth data/test_truth.csv
python examples/evaluate.py --pred outputs/sub_gr_legacy.csv --truth data/test_truth.csv
python examples/evaluate.py --pred outputs/sub_gr_regularized.csv --truth data/test_truth.csv
```

**Important:** the commands above are a smoke-test workflow, not a leakage-safe benchmark. The generator's current train/test loop does not itself implement cross-validation or parameter tuning. Do not use the same 20 wells to tune and report final performance.

**مهم:** الأوامر أعلاه تمثل سير عمل لاختبار أولي (smoke test)، وليست معياراً يمنع تسرب البيانات. ولا تنفذ حلقة التدريب/الاختبار الحالية في المولّد التحقق المتقاطع أو ضبط المعاملات بحد ذاتها. لا تستخدم الآبار العشرين نفسها لضبط المعاملات والإبلاغ عن الأداء النهائي.

## Current evidence status | حالة الأدلة الحالية

- Reported metrics: user-provided; not independently reproduced.
  المقاييس المبلغ عنها: مقدمة من المستخدم؛ ولم يُعَد إنتاجها بصورة مستقلة.
- Legacy and regularized source: committed separately for transparent comparison.
  الشيفرة القديمة والمنتظمة: محفوظة في commits منفصلة لإتاحة المقارنة بشفافية.
- Independent holdout evaluation: pending.
  التقييم المستقل على مجموعة محجوزة: لم يُنجز بعد.
- Real-well validation: not available / not established.
  التحقق على آبار حقيقية: غير متاح / لم يثبت.
