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

## Evidence status | حالة الأدلة

This is a separate synthetic experiment. Its implementation and CI execution do not establish geological validity or performance on ROGII data. Report per-well RMSE, macro RMSE, win rate, seed, field mode, noise, neighborhood size, and code revision. A linear-control pass is a correctness check, not evidence of nonlinear predictive gain.

هذه تجربة اصطناعية مستقلة. ولا يثبت تنفيذها أو تشغيلها في CI صلاحيتها الجيولوجية أو أداءها على بيانات ROGII. يجب الإبلاغ عن RMSE لكل بئر ومتوسط RMSE ومعدل التفوق والبذرة ونمط الحقل والضوضاء وحجم الجوار وإصدار الشيفرة. اجتياز الضابط الخطي فحص لصحة التنفيذ، وليس دليلاً على مكسب تنبؤي في الحقل غير الخطي.
