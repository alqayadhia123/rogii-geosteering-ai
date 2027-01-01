# Results ledger | سجل النتائج

## Verified repository results | النتائج المثبتة في المستودع

No real-well benchmark has been independently reproduced in this repository. Synthetic experiments with recorded commands, seeds, code revisions, and CI evidence are documented below; they must not be interpreted as field validation.

لم يُعَد إنتاج أي معيار أداء على آبار حقيقية بصورة مستقلة في هذا المستودع. وتُوثق أدناه التجارب الاصطناعية بأوامرها وبذورها وإصدارات الشيفرة وأدلة CI؛ ولا يجوز تفسيرها على أنها تحقق ميداني.

## Historical user-provided synthetic figures (unverified) | أرقام اصطناعية تاريخية قدمها المستخدم (غير متحقق منها)

### Earlier small synthetic run | تجربة اصطناعية صغيرة سابقة

The following figures were supplied in project discussion and have not been independently reproduced:

الأرقام التالية وردت في نقاش المشروع ولم يُعَد إنتاجها بصورة مستقلة:

| Method / الطريقة | Reported RMSE / RMSE المبلغ عنه | Status / الحالة |
|---|---:|---|
| last_tvt | 15.20 | User-provided; unverified / مقدمة من المستخدم؛ غير متحقق منها |
| flat_top | 17.59 | User-provided; unverified / مقدمة من المستخدم؛ غير متحقق منها |
| lin_top | 5.80 | User-provided; unverified / مقدمة من المستخدم؛ غير متحقق منها |

These values were reported on 600 synthetic post-PS rows. The generator includes a linear dip component, so lin_top is structurally advantaged.

أُبلغ عن هذه القيم على 600 صف اصطناعي بعد PS. ويتضمن المولّد مكوّناً خطياً للميل، ولذلك يتمتع نموذج lin_top بأفضلية بنيوية ناتجة عن طريقة إنشاء البيانات.

### Later 20-well GR comparison | مقارنة GR اللاحقة على 20 بئراً

A later project update supplied a comparison over 20 test wells and 6,000 post-PS rows:

قدم تحديث لاحق للمشروع مقارنة شملت 20 بئر اختبار و6,000 صف بعد PS:

| Method / الطريقة | Reported overall RMSE / RMSE الإجمالي المبلغ عنه | Median per-well RMSE / وسيط RMSE لكل بئر | Worst-well RMSE / RMSE أسوأ بئر |
|---|---:|---:|---:|
| last_tvt | 14.58 | 13.16 | 24.32 |
| lin_top | 5.79 | 5.38 | 8.12 |
| Legacy GR matching (window 30, search ±40) / مطابقة GR القديمة (نافذة 30، بحث ±40) | 12.41 | 5.62 | 26.18 |
| Regularized GR matching (window 60, search ±12, shift penalty) / مطابقة GR المنتظمة (نافذة 60، بحث ±12، عقوبة الإزاحة) | 2.66 | 0.91 | 7.84 |

The update also reports that regularized GR matching beat lin_top on 18 of 20 wells. All values in this subsection are **user-provided and unverified**: source prediction/truth files, exact seeds, frozen parameters, and execution logs were not available for independent audit. The parameter selection was reportedly performed after observing these test wells, so this is not an unbiased holdout estimate.

ويذكر التحديث أيضاً أن مطابقة GR المنتظمة تفوقت على lin_top في 18 بئراً من أصل 20. جميع القيم في هذا القسم **مقدمة من المستخدم وغير متحقق منها**؛ إذ لم تتوفر ملفات التنبؤ والحقيقة الأصلية أو البذور الدقيقة أو المعاملات المجمدة أو سجلات التشغيل لإجراء تدقيق مستقل. كما ورد أن اختيار المعاملات تم بعد الاطلاع على آبار الاختبار هذه، ولذلك لا تمثل النتائج تقديراً غير متحيز لمجموعة اختبار محجوزة.

See [GR-matching benchmark notes](gr_matching_benchmark.md) for interpretation, leakage cautions, and a reproduction protocol.

راجع [ملاحظات معيار مطابقة GR](gr_matching_benchmark.md) للاطلاع على التفسير والتنبيهات المتعلقة بتسرب البيانات وبروتوكول إعادة الإنتاج.

## Evidence requirements | متطلبات الأدلة

Do not mark a result verified until the repository contains or references:

لا تصنّف أي نتيجة على أنها مثبتة قبل أن يحتوي المستودع على العناصر التالية أو يشير إليها:

- exact generator arguments and seed list;
  معاملات المولّد الدقيقة وقائمة البذور؛
- frozen model parameters;
  معاملات النموذج المجمدة؛
- command lines and code revision;
  أوامر التشغيل وإصدار الشيفرة؛
- prediction and truth artifact hashes;
  بصمات ملفات التنبؤ والحقيقة؛
- overall and per-well metrics from a reproducible run;
  المقاييس الإجمالية ومقاييس كل بئر الناتجة عن تشغيل قابل لإعادة الإنتاج؛
- evidence that tuning did not use final holdout wells.
  دليل على أن ضبط المعاملات لم يستخدم آبار مجموعة الاختبار النهائية المحجوزة.

These figures are synthetic only. They are not real-data results and do not demonstrate geological or competition performance.

هذه الأرقام اصطناعية فقط. وليست نتائج على بيانات حقيقية، ولا تثبت الأداء الجيولوجي أو الأداء في المسابقات.

## Spatial dip: negative synthetic result | الميل المكاني: نتيجة اصطناعية سلبية

A reproducible full-size LOOW ablation (16 wells × 500 rows, seed 2027, `k=100`) found no improvement over `lin_top` on the nonlinear synthetic generator:

أظهرت تجربة LOOW كاملة قابلة لإعادة الإنتاج (16 بئراً × 500 صف، البذرة 2027، `k=100`) عدم وجود تحسن على `lin_top` في المولّد الاصطناعي غير الخطي:

| Scenario / السيناريو | `lin_top` macro RMSE | Spatial macro RMSE | Spatial win rate |
|---|---:|---:|---:|
| Nonlinear + slope noise 0.0015 + undulation 2.0 / غير خطي مع ضوضاء وتموج | 1.8915167 | 2.2214749 | 37.5% |
| Nonlinear, zero slope noise, zero undulation / غير خطي بلا ضوضاء أو تموج | approximately 0 | 1.2419920 | 0% |

Evidence: CI full-size ablation on commit `79701b3` ([run 53211639859](https://github.com/alqayadhia123/rogii-geosteering-ai/actions/runs/53211639859)). The subsequent PR head `5e7e762` passed the full Python 3.10/3.11/3.12 CI matrix ([run 53211857859](https://github.com/alqayadhia123/rogii-geosteering-ai/actions/runs/53211857859)). The metric table was not rerun on that later head.

الدليل: تجربة الإزالة الكاملة في CI على commit `79701b3` ([التشغيل 53211639859](https://github.com/alqayadhia123/rogii-geosteering-ai/actions/runs/53211639859)). واجتاز رأس PR اللاحق `5e7e762` مصفوفة CI كاملة على Python 3.10/3.11/3.12 ([التشغيل 53211857859](https://github.com/alqayadhia123/rogii-geosteering-ai/actions/runs/53211857859)). لم يُعَد تشغيل جدول المقاييس على ذلك الرأس اللاحق.

**Interpretation / التفسير:** the raw per-well `d(TopZ)/d(MD)` slope is directional and is not directly comparable across wells with different azimuths. A future candidate would estimate local `(gx, gy)` per neighbor, aggregate the vector components, and project onto the target-well direction. A separate vector-gradient follow-up is now implemented and evaluated with spatial-blocked validation; see [vector-gradient results](spatial_gradient.md). It does not revise the raw-slope negative result above. These synthetic results do not establish real-field performance.

**التفسير:** ميل `d(TopZ)/d(MD)` الخام لكل بئر كمية اتجاهية، ولا يمكن مقارنته مباشرةً بين آبار تختلف في السمت. والبديل المستقبلي المرشح هو تقدير `(gx, gy)` محلياً لكل جار، وتجميع مركبتي المتجه، ثم الإسقاط على اتجاه البئر الهدف. نُفذت تجربة منفصلة للتدرج المتجهي وقُيّمت بتحقق مكاني محجوب؛ راجع [نتائج التدرج المتجهي](spatial_gradient.md). ولا تغيّر هذه التجربة النتيجة السلبية السابقة لطريقة الميل الخام. ولا تثبت هذه النتائج الاصطناعية الأداء في الحقول الحقيقية.


## Vector gradient: positive synthetic result | التدرج المتجهي: نتيجة اصطناعية إيجابية

A separate shared-surface generator and four-fold 2×2 spatial-block CV evaluated 16 wells × 500 rows, with 12 training wells per fold, PS ratio 0.4, `k=100`, `n_local=1000`, power 2, and measurement noise 0.2. The full experiment is CI run [53214548422](https://github.com/alqayadhia123/rogii-geosteering-ai/actions/runs/53214548422), on the vector-gradient PR head.

استخدم مولّد منفصل لسطح مشترك وتحقق مكاني بأربع طيات وكتل 2×2 لتقييم 16 بئراً × 500 صف، مع 12 بئراً تدريبياً في كل طية، ونسبة PS تساوي 0.4، و`k=100`، و`n_local=1000`، وقوة وزن 2، وضوضاء قياس 0.2. التجربة الكاملة في تشغيل CI [53214548422](https://github.com/alqayadhia123/rogii-geosteering-ai/actions/runs/53214548422)، على رأس PR الخاص بالتدرج المتجهي.

| Scenario / السيناريو | `lin_top` macro RMSE | Raw-slope IDW macro RMSE | Vector-gradient macro RMSE | Vector win rate |
|---|---:|---:|---:|---:|
| Nonlinear, seed 2027 / غير خطي، البذرة 2027 | 0.6505730 | 4.4013559 | 0.5184825 | 75% |
| Nonlinear, seed 2028 / غير خطي، البذرة 2028 | 0.7058269 | 4.4412273 | 0.4854676 | 75% |
| Linear, zero-noise control / خطي بلا ضوضاء | ~7.7e-13 | 3.2398787 | ~1.8e-11 | 0% |

On the two nonlinear seeds, vector-gradient transfer reduced macro RMSE and beat `lin_top` on 12/16 wells in each run. In the linear control, both `lin_top` and vector gradient recovered the surface to numerical precision; this is a correctness control, not a vector-model win. The raw directional-slope IDW baseline remained substantially worse.

في بذرتي الحقل غير الخطي، خفّض نقل التدرج المتجهي متوسط RMSE وتفوق على `lin_top` في 12 بئراً من أصل 16 في كل تشغيل. وفي الضابط الخطي، استعاد كل من `lin_top` والتدرج المتجهي السطح بدقة عددية؛ وهذا ضابط صحة وليس تفوقاً للنموذج المتجهي. وظل خط أساس IDW على الميل الاتجاهي الخام أسوأ بوضوح.

**Interpretation / التفسير:** this is a positive result for this shared-surface synthetic generator and these fixed settings only. It is not evidence of geological generalization, field performance, or ROGII compatibility. The study currently covers two nonlinear seeds and one designed surface family; broader field-like synthetic scenarios and lawful real-data validation remain open.

**التفسير:** هذه نتيجة إيجابية لهذا المولّد الاصطناعي ذي السطح المشترك وهذه الإعدادات الثابتة فقط. وليست دليلاً على التعميم الجيولوجي أو الأداء الميداني أو التوافق مع ROGII. تغطي الدراسة حالياً بذرتين غير خطيتين وعائلة سطح مصممة واحدة؛ ولا تزال السيناريوهات الاصطناعية الأوسع والتحقق القانوني ببيانات حقيقية أعمالاً مفتوحة.

## Statistical uncertainty | عدم اليقين الإحصائي

A paired cluster bootstrap over the four held-out spatial blocks (200,000 replicates, RNG seed 42), using the retained per-well result tables, estimated baseline-minus-vector macro RMSE differences of 0.1321 (95% interval [-0.1353, 0.3994]) for seed 2027 and 0.2204 (95% interval [-0.0792, 0.5199]) for seed 2028. Both intervals include zero. Only four spatial blocks were available, so uncertainty is substantial; do not describe the 75% per-well win rate as statistically conclusive.

أظهر Bootstrap عنقودي مقترن على الكتل المكانية الأربع المحجوزة (200,000 تكرار، وبذرة RNG تساوي 42)، باستخدام جداول النتائج المحفوظة لكل بئر، فروقاً مقدرة لمتوسط RMSE (خط الأساس ناقص المتجه) قدرها 0.1321 (فاصل 95%: [-0.1353, 0.3994]) للبذرة 2027، و0.2204 (فاصل 95%: [-0.0792, 0.5199]) للبذرة 2028. يشمل الفاصلان الصفر. لم تتوفر سوى أربع كتل مكانية، ولذلك يظل عدم اليقين كبيراً؛ ولا تصف معدل الفوز البالغ 75% بأنه حاسم إحصائياً.
