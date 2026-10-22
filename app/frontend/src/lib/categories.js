// Display names and colors of the classifier categories (same order as the backend).
export const CATEGORIES = {
  SCOPE: { name: 'نطاق العمل', color: '#2a78d6' },
  PAY: { name: 'الدفع', color: '#1a7f5a' },
  TIME: { name: 'المدة والتسليم', color: '#b26a00' },
  CHG: { name: 'التعديلات', color: '#6250d6' },
  END: { name: 'إنهاء العقد', color: '#c2410c' },
  CLIENT: { name: 'التزامات العميل', color: '#0e7490' },
  REL: { name: 'علاقة الطرفين', color: '#7c5c3b' },
  CONF: { name: 'السرية', color: '#9d174d' },
  IP: { name: 'الملكية الفكرية', color: '#4d7c0f' },
  LIAB: { name: 'الضمان والمسؤولية', color: '#b91c1c' },
  DISP: { name: 'تسوية النزاعات', color: '#1e40af' },
  LAW: { name: 'القانون الواجب التطبيق', color: '#475569' },
  COPY: { name: 'نسخ العقد واللغة', color: '#8a6d1d' },
  OTHER: { name: 'أخرى', color: '#857975' },
}

export const ORDER = Object.keys(CATEGORIES)

export const category = (code) => CATEGORIES[code] || { name: code, color: '#857975' }

// Risk kinds returned by the extraction modules
export const KINDS = {
  'خطر': { cls: 'risk', rank: 0 },
  'تنبيه': { cls: 'alert', rank: 1 },
  'فحص': { cls: 'check', rank: 2 },
}
export const kind = (k) => KINDS[k] || { cls: 'check', rank: 3 }
