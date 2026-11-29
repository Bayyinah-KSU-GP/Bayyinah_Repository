const BENEFITS = [
  { icon: '▤', title: 'افهم البنود', body: 'شرح مبسط لمعنى كل بند، ونصه الأصلي بجانبه للمطابقة.' },
  { icon: '◇', title: 'انتبه للمخاطر', body: 'ملاحظات مرتبطة بدليل من نص العقد، لا أحكام بلا سند.' },
  { icon: '⌕', title: 'اكتشف الغموض والنواقص', body: 'مواضع الغموض، والفراغات غير المعبأة، والفئات المهمة التي لم يذكرها العقد.' },
]
const FACTS = [
  { title: 'عقود الخدمات بالعربية', body: 'مصمَّمة لعقود العاملين المستقلين والمنشآت الصغيرة في السعودية.' },
  { title: 'نساعدك تفهم عقدك', body: 'نوضح البنود والمخاطر المحتملة، والقرار يبقى لك.' },
]

export default function Home({ offline }) {
  return (
    <div className="landing landing-premium" dir="rtl">
      <section className="landing-hero" aria-labelledby="hero-title">
        <div className="wave wave-one" aria-hidden="true" /><div className="wave wave-two" aria-hidden="true" /><div className="wave wave-three" aria-hidden="true" />
        <div className="premium-hero-layout">
          <div className="premium-hero-copy">
            <span className="eyebrow">بيّنة · تحليل عقود الخدمات</span>
            <h1 id="hero-title">افهم عقدك<br />قبل التوقيع</h1>
            <p>نساعدك على فهم بنود عقدك، والانتباه للمخاطر والغموض والنواقص بلغة واضحة.</p>
            <a className="landing-cta" href="#/analyze">حلّل عقدك <span aria-hidden="true">←</span></a>
            <span className="landing-note">ارفع ملف العقد أو أدخل نصه</span>
          </div>
          <div className="premium-hero-art" aria-hidden="true">
            <div className="paper-stack"><div className="paper-back" /><div className="paper-middle" /><div className="paper-front"><div className="paper-heading">عقد خدمات</div><div className="paper-rule long" /><div className="paper-rule" /><div className="paper-rule medium" /><div className="paper-rule long" /><div className="paper-rule short" /><img src="/logo.png" alt="" /></div></div>
          </div>
        </div>
      </section>

      {offline && <div className="notice notice-warn landing-offline" role="status">الواجهة جاهزة، لكن خادم التحليل غير متصل. شغّل الـ Backend قبل تجربة التحليل.</div>}

      <section className="landing-benefits" aria-labelledby="benefits-title">
        <div className="landing-section-intro"><span className="section-kicker">قراءة أكثر وضوحًا</span><h2 id="benefits-title">التفاصيل التي تستحق انتباهك</h2></div>
        <div className="benefit-grid">{BENEFITS.map((b) => <article className="benefit" key={b.title}><span className="benefit-icon" aria-hidden="true">{b.icon}</span><h3>{b.title}</h3><p>{b.body}</p></article>)}</div>
      </section>

      <section className="premium-evidence" aria-labelledby="evidence-title">
        <div className="premium-evidence-inner">
          <div>
            <span className="section-kicker">من النص إلى المعنى</span>
            <h2 id="evidence-title">كل ملاحظة، ولها سند.</h2>
            <p>اقرأ شرح البند، وارجع إلى عبارته الأصلية، وميّز بين المخاطر والتنبيهات والغموض والمعلومات الناقصة.</p>
          </div>
          <div className="sample card" role="img" aria-label="مثال توضيحي على بند وشرحه وخطر مرصود">
            <span className="sample-tag">مثال توضيحي · ليس عقدًا حقيقيًا</span>
            <p className="contract-text">يحق للطرف الأول إنهاء العقد في أي وقت <mark className="hl hl-risk">دون إشعار مسبق ودون أي تعويض</mark> للطرف الثاني.</p>
            <div className="rv-explain">
              <div className="rv-explain-head"><strong>شرح مبسط للبند</strong></div>
              <p>يعطي هذا البند العميل حق إنهاء العقد في أي وقت، بلا إشعار ولا تعويض لمقدم الخدمة.</p>
            </div>
            <div className="risk-card risk"><div className="risk-head"><span className="badge risk">خطر</span><span className="risk-name">يحق للعميل الإنهاء دون إشعار أو تعويض</span><span className="cat-tag">إنهاء العقد</span></div></div>
          </div>
        </div>
      </section>

      <section className="landing-journey" aria-labelledby="journey-title">
        <div className="landing-section-intro">
          <h2 id="journey-title">من العقد إلى رؤية أوضح</h2>
          <p>ارفع ملف العقد أو أدخل نصه، ثم راجع النتائج والبنود وأدلتها بعد اكتمال التحليل.</p>
        </div>
        <ol className="journey-track">
          <li><span className="how-n">1</span><span>ارفع ملف العقد أو أدخل نصه</span></li>
          <li><span className="how-n">2</span><span>انتظر اكتمال التحليل</span></li>
          <li><span className="how-n">3</span><span>راجع نتائج التحليل</span></li>
        </ol>
      </section>

      <section className="landing-facts" aria-label="ما تحتاج أن تعرفه">
        {FACTS.map((f) => <div key={f.title} className="fact"><strong>{f.title}</strong><p>{f.body}</p></div>)}
      </section>

      <section className="landing-cta-band">
        <h2>جاهز تقرأ عقدك بوضوح؟</h2>
        <a className="landing-cta" href="#/analyze">ابدأ التحليل <span aria-hidden="true">←</span></a>
      </section>
    </div>
  )
}
