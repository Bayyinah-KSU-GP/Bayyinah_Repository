import { formatContractDate } from '../lib/format.js'

// Contract parties and basic information from the preamble (one generative AI request on the contract text)

const LABELS = {
  contract_title: 'عنوان العقد',
  contract_date: 'تاريخ إبرام العقد',
  contract_city: 'مدينة إبرام العقد',
  first_party_name: 'الاسم',
  first_party_role: 'الدور في العقد',
  second_party_name: 'الاسم',
  second_party_role: 'الدور في العقد',
}

// found: the value; missing / blank / needs_review: the notebook's Arabic value, shown as a warning
function Field({ label, rec }) {
  if (!rec) return null
  const warn = rec.status !== 'found'
  return (
    <div className={warn ? 'field warn' : 'field'} title={rec.evidence ? `من العقد: «${rec.evidence}»` : undefined}>
      <div className="field-label">{label}</div>
      <div className="field-value">{label === LABELS.contract_date && rec.status === 'found' ? formatContractDate(rec.value) : rec.value}</div>
    </div>
  )
}

function Party({ title, f, prefix, provider }) {
  return (
    <div className="party">
      <div className="party-head">
        <span className="clause-title">{title}</span>
        {provider && <span className="tag-ok">مقدم الخدمة</span>}
      </div>
      <div className="fields">
        <Field label={LABELS[`${prefix}_name`]} rec={f[`${prefix}_name`]} />
        <Field label={LABELS[`${prefix}_role`]} rec={f[`${prefix}_role`]} />
      </div>
    </div>
  )
}

export default function PartiesCard({ parties }) {
  if (!parties || parties.status === 'not_configured') return null
  if (parties.status !== 'ok' || !parties.fields) {
    return (
      <section className="card section">
        <h2>أطراف العقد</h2>
        <p className="muted">ما قدرنا نستخرج أطراف العقد هالمرة، وباقي النتيجة سليمة.</p>
      </section>
    )
  }
  const f = parties.fields
  const p = parties.provider_party
  const provider = p?.status === 'found' ? p.value : null

  return (
    <section className="card section">
      <h2>أطراف العقد</h2>
      <p className="muted">
        {provider
          ? `مقدم الخدمة في هذا العقد هو ${provider}.`
          : 'ما اتضح من نص العقد مين مقدم الخدمة، تأكد منه بنفسك.'}
        {' '}مرّر المؤشر على أي معلومة عشان تشوف النص اللي أخذناها منه.
      </p>
      <div className="parties">
        <Party title="الطرف الأول" f={f} prefix="first_party" provider={provider === 'الطرف الأول'} />
        <Party title="الطرف الثاني" f={f} prefix="second_party" provider={provider === 'الطرف الثاني'} />
      </div>
      <div className="fields">
        <Field label={LABELS.contract_title} rec={f.contract_title} />
        <Field label={LABELS.contract_date} rec={f.contract_date} />
        <Field label={LABELS.contract_city} rec={f.contract_city} />
      </div>
    </section>
  )
}
