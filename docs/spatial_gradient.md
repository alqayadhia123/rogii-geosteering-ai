# Vector-gradient transfer | نقل التدرج المتجهي

## Hypothesis | الفرضية

A per-well slope, d(TopZ)/d(MD), is a directional derivative. Averaging those scalar slopes across wells with different azimuths mixes derivatives measured along different directions. This experiment instead estimates a local 2-D gradient, (gx, gy), from neighboring training-well observations of TopZ = TVT + Z, then projects that gradient onto each target-path displacement.

يمثل ميل كل بئر، d(TopZ)/d(MD)، مشتقة اتجاهية. ويؤدي متوسط هذه الميول العددية بين آبار ذات سموت مختلفة إلى خلط مشتقات مقاسة على اتجاهات مختلفة. يقدّر هذا الاختبار بدلاً من ذلك تدرجاً ثنائياً محلياً (gx, gy) من قياسات الآبار التدريبية المجاورة لـ TopZ = TVT + Z، ثم يسقط التدرج على إزاحة مسار البئر الهدف.

## Synthetic design | التصميم الاصطناعي

`examples/generate_vector_gradient_synthetic.py` creates multiple wells sampling one shared 2-D scalar surface. Well azimuths vary to make both gradient components identifiable. The linear field is an exact-recovery control; the nonlinear field adds smooth spatial curvature. Measurement noise is applied to observed TopZ, while the held-out post-PS truth is kept separately.

ينشئ `examples/generate_vector_gradient_synthetic.py` آباراً متعددة تقيس سطحاً مكانياً ثنائياً مشتركاً. تختلف سموت الآبار حتى يمكن تحديد مركبتي التدرج. ويمثل الحقل الخطي ضابطاً للاستعادة الدقيقة، بينما يضيف الحقل غير الخطي انحناءً مكانياً سلساً. تُضاف ضوضاء القياس إلى TopZ المرصود، وتُحفظ حقيقة ما بعد PS للبئر المحجوز منفصلة.

## Estimator | المقدّر

At each target-path segment midpoint, the estimator selects nearby observations from training wells and fits a distance-weighted local plane. It expands the neighborhood when fewer than three distinct wells are represented or the weighted design is rank-deficient/ill-conditioned. The estimated gradient is integrated along the known target X/Y path from the final observed TopZ anchor. The target API rejects a TVT column to make truth leakage explicit.

عند منتصف كل مقطع من مسار البئر الهدف، يختار المقدّر قياسات قريبة من الآبار التدريبية ويُلائم مستوى محلياً موزوناً بالمسافة. ويوسّع نطاق الجوار إذا لم يتمثل فيه ثلاثة آبار مستقلة على الأقل أو كان التصميم الموزون ناقص الرتبة أو سيئ التكييف. ثم يدمج التدرج المقدّر على مسار X/Y المعروف انطلاقاً من آخر نقطة TopZ مرصودة. وترفض واجهة الهدف وجود عمود TVT لتوضيح منع تسرب الحقيقة.

## Validation protocol | بروتوكول التحقق

`examples/cv_vector_gradient.py` uses spatial-blocked validation: each fold holds out a 2×2 block of wells, not a randomly selected individual well. Every held-out block is predicted using only the remaining wells. It compares `lin_top`, raw directional-slope IDW, and the vector-gradient estimator. Use identical target wells, PS boundaries, and seeds for all methods.

يستخدم `examples/cv_vector_gradient.py` تحققاً مكانياً محجوباً: تحجز كل طية كتلة مكانية 2×2 من الآبار، بدلاً من حجز بئر منفرد عشوائياً. ويُتنبأ بكل كتلة محجوزة باستخدام الآبار المتبقية فقط. وتقارن التجربة بين `lin_top` وIDW على الميل الاتجاهي الخام ومقدّر التدرج المتجهي. تُستخدم الآبار وحدود PS والبذور نفسها لجميع الطرق.

Example commands:

```bash
python examples/cv_vector_gradient.py --n-wells 16 --rows 500 --seed 2027 --k 100 --n-local 1000 --field-mode nonlinear --measurement-noise 0.2 --out vector_gradient_seed2027.csv
python examples/cv_vector_gradient.py --n-wells 16 --rows 500 --seed 2028 --k 100 --n-local 1000 --field-mode nonlinear --measurement-noise 0.2 --out vector_gradient_seed2028.csv
python examples/cv_vector_gradient.py --n-wells 16 --rows 500 --seed 2027 --k 100 --n-local 1000 --field-mode linear --measurement-noise 0 --out vector_gradient_linear_control.csv
```

## Observed synthetic results | النتائج الاصطناعية المرصودة

The full experiment used 16 wells × 500 rows, four held-out 2×2 spatial blocks, 12 training wells per fold, PS ratio 0.4, `k=100`, `n_local=1000`, inverse-distance power 2, and measurement noise 0.2. Full-size runs were recorded by CI run [53214874249](https://github.com/alqayadhia123/rogii-geosteering-ai/actions/runs/53214874249).

استخدمت التجربة الكاملة 16 بئراً × 500 صف، وأربع كتل مكانية محجوزة بحجم 2×2، و12 بئراً تدريبياً في كل طية، ونسبة PS تساوي 0.4، و`k=100`، و`n_local=1000`، وقوة وزن عكسي للمسافة تساوي 2، وضوضاء قياس 0.2. سُجلت التشغيلات الكاملة في CI رقم [53214874249](https://github.com/alqayadhia123/rogii-geosteering-ai/actions/runs/53214874249).

| Scenario / السيناريو | Baseline macro RMSE | Raw-slope IDW macro RMSE | Vector-gradient macro RMSE | Vector win rate |
|---|---:|---:|---:|---:|
| Nonlinear, seed 2027 / غير خطي، البذرة 2027 | 0.6505730 | 4.4013559 | 0.5184825 | 75% |
| Nonlinear, seed 2028 / غير خطي، البذرة 2028 | 0.7058269 | 4.4412273 | 0.4854676 | 75% |
| Linear, zero-noise control / حقل خطي بلا ضوضاء | ~7.7e-13 | 3.2398787 | ~1.8e-11 | 0% |

On both nonlinear seeds, vector-gradient transfer reduced macro RMSE relative to `lin_top` and won on 12 of 16 held-out wells. The linear control recovered the plane to numerical precision; `lin_top` was also exact to numerical precision, so this control is a correctness check, not a predictive win. Raw directional-slope IDW remained substantially worse.

في بذرتي الحقل غير الخطي، خفّض نقل التدرج المتجهي متوسط RMSE مقارنةً بـ `lin_top` وتفوق في 12 بئراً من أصل 16. واستعاد الضابط الخطي المستوى بدقة عددية؛ وكان `lin_top` دقيقاً عددياً أيضاً، لذا فهذا الضابط اختبار صحة وليس تفوقاً تنبؤياً. وظل IDW على الميل الاتجاهي الخام أسوأ بوضوح.

These are positive results on this particular synthetic shared-surface generator only. The experiment uses two nonlinear seeds and one designed surface family; it does not establish robustness to faults, stratigraphic discontinuities, anisotropy, real well spacing, or geological uncertainty. No ROGII or field data were used.

هذه نتائج إيجابية على مولّد اصطناعي محدد لسطح مشترك فقط. تستخدم التجربة بذرتين للحقل غير الخطي وعائلة سطح مصممة واحدة؛ ولا تثبت المتانة أمام الفوالق أو الانقطاعات الطباقية أو تفاوت الاتجاهات أو تباعد الآبار الحقيقي أو عدم اليقين الجيولوجي. لم تُستخدم أي بيانات ROGII أو بيانات ميدانية.


A paired cluster bootstrap was computed from the retained per-well CSV artifact, resampling the four held-out spatial blocks (200,000 replicates, RNG seed 42). The mean per-well RMSE difference (baseline minus vector; positive favors vector) was 0.1321 for seed 2027, with a 95% interval of [-0.1353, 0.3994], and 0.2204 for seed 2028, with a 95% interval of [-0.0792, 0.5199]. Both intervals include zero. With only four spatial blocks, uncertainty remains substantial; the 75% per-well win rate is descriptive, not decisive statistical evidence.

أُجري Bootstrap مقترن على مستوى الكتل باستخدام ملف النتائج المحفوظ، مع إعادة أخذ عينات من الكتل المكانية الأربع المحجوزة (200,000 تكرار، وبذرة RNG تساوي 42). بلغ متوسط فرق RMSE لكل بئر (خط الأساس ناقص المتجه؛ والقيمة الموجبة لصالح المتجه) 0.1321 للبذرة 2027، بفاصل 95% مقداره [-0.1353, 0.3994]، و0.2204 للبذرة 2028، بفاصل [-0.0792, 0.5199]. يشمل الفاصلان الصفر. ومع وجود أربع كتل مكانية فقط، يظل عدم اليقين كبيراً؛ ومعدل الفوز البالغ 75% وصفٌ للنتائج وليس دليلاً إحصائياً حاسماً.

## Evidence status | حالة الأدلة

This is a separate synthetic experiment. Its implementation and CI execution do not establish geological validity or performance on ROGII data. Per-well result tables are retained as the `spatial-experiment-results` CI artifact. Report per-well RMSE, macro RMSE, win rate, seed, field mode, noise, neighborhood size, and code revision. A linear-control pass is a correctness check, not evidence of nonlinear predictive gain.

هذه تجربة اصطناعية مستقلة. ولا يثبت تنفيذها أو تشغيلها في CI صلاحيتها الجيولوجية أو أداءها على بيانات ROGII. تُحفظ جداول نتائج كل بئر ضمن ملف CI المرفق `spatial-experiment-results`. يجب الإبلاغ عن RMSE لكل بئر ومتوسط RMSE ومعدل التفوق والبذرة ونمط الحقل والضوضاء وحجم الجوار وإصدار الشيفرة. اجتياز الضابط الخطي فحص لصحة التنفيذ، وليس دليلاً على مكسب تنبؤي في الحقل غير الخطي.
