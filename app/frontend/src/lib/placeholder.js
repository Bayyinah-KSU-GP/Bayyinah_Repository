// Display-only guard: template amounts and invalid dates are not agreed values.
const amount = /(?:\(?\s*[0٠۰]{2,3}\s*[,،٫.]\s*[0٠۰]{3}\s*\)?)/u
const date = /(?:\b(?:19|20)\d{2}[/-][0٠۰]{1,2}[/-]\d{1,2}\b|\b(?:19|20)\d{2}[/-]\d{1,2}[/-][0٠۰]{1,2}\b)/u
export function templateWarning(value) {
  const text = String(value ?? '')
  if (amount.test(text)) return 'المبلغ الظاهر خانة نموذجية غير معبأة، وليس مبلغًا متفقًا عليه.'
  if (date.test(text)) return 'التاريخ الظاهر غير مكتمل ولا يصلح موعدًا تعاقديًا معتمدًا.'
  return ''
}
