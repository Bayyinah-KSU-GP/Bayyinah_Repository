// Smoke test for the exported report: node scripts/report-smoke.mjs  (no browser or npm install needed)
import assert from 'node:assert/strict'
import { buildReportHtml } from '../src/lib/exportReport.js'

const contract = {
  file_name: 'عقد.pdf', created_at: '2026-11-22T10:00:00Z', input_type: 'pdf',
  units: [{ unit_id: 'C1', title: 'الدفع', text: 'المبلغ (000,000) ريال <script>alert(1)</script>', categories: ['PAY'], pages: [1] }],
  unfilled: [{ unit_id: 'C1', title: 'الدفع', kind: 'unfilled_field', excerpts: ['(000,000)'] }],
  missing: [{ name: 'إنهاء العقد' }],
  analysis: [
    { category: 'PAY', name: 'الدفع', status: 'ok', unit_ids: ['C1'], fields: [], lists: [],
      risks: [{ risk_id: 'PAY-R1', name: 'مبلغ غير معبأ', kind: 'خطر', found: true, quotes: ['(000,000) ريال'], clauses: ['C1'], basis: 'clause', why: 'استندنا إلى النص المقتبس من البند C1.', related_blanks: ['C1'] },
        { risk_id: 'SCOPE-R05', name: 'توسيع النطاق', kind: 'خطر', found: true, needs_review: true, quotes: ['أي أعمال أخرى'], clauses: ['C1'], basis: 'unclear', context_note: 'ملاحظة سياقية', context_clause: 'C1.9', context_quote: 'بالمراسلات الرسمية', review_reason: 'ملاحظة سياقية' }] },
    { category: 'TIME', name: 'المدة والتسليم', status: 'error', unit_ids: [], fields: [], lists: [], risks: [] },
  ],
}

const html = buildReportHtml(contract, 1000)
assert.ok(!html.includes('<script>alert'), 'clause text must be escaped')
assert.ok(html.includes('التحليل جزئي'), 'a failed category must produce the partial-analysis banner')
assert.ok(html.includes('مبلغ غير معبأ'), 'confirmed risks must be listed')
assert.ok(html.includes('hl-risk'), 'evidence must be highlighted in the clause text')
assert.ok(html.includes('موجود لكنه غير واضح'), 'basis labels must distinguish vague from missing')
assert.ok(html.includes('بالمراسلات الرسمية'), 'the qualifying clause must be quoted')
assert.ok(html.includes('يرتبط بخانة غير معبأة'), 'risks must point to the related blank')
assert.ok(html.includes('إنهاء العقد'), 'missing important categories must be listed')

const bare = buildReportHtml({ units: [], unfilled: [] }, null)   // nothing analysed: must not throw
assert.ok(bare.includes('لم يُجرَ تحليل'))
console.log('report smoke test: OK')

const { formatContractDate } = await import('../src/lib/format.js')
assert.equal(formatContractDate('07041442 هـ، الموافق 23112020 م'), '07/04/1442 هـ، الموافق 23/11/2020 م')
assert.equal(formatContractDate('2020/11/23'), '2020/11/23')
assert.equal(formatContractDate('99112020 م'), '99112020 م')
assert.equal(formatContractDate('٠٧٠٤١٤٤٢ هـ'), '٠٧/٠٤/١٤٤٢ هـ')
assert.equal(formatContractDate('23112020'), '23112020')
const dated = buildReportHtml({...contract, parties:{status:'ok', fields:{contract_date:{status:'found',value:'23112020 م'}}}}, 1000)
assert.ok(dated.includes('23/11/2020 م'))

assert.equal(formatContractDate('07041442/ هـ، الموافق 23112020/ م'), '07/04/1442 هـ، الموافق 23/11/2020 م')
assert.equal(formatContractDate('07/04/1442/ هـ، الموافق 23/11/2020/ م'), '07/04/1442 هـ، الموافق 23/11/2020 م')
assert.equal(formatContractDate('07/04/1442 هـ/، الموافق 23/11/2020 م/'), '07/04/1442 هـ، الموافق 23/11/2020 م')
