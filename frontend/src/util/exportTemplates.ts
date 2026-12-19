/**
 * Utility for generating various export formats (HTML, etc.) for briefings.
 * Labels and dates follow the app language (POV-245).
 */
import i18n from 'i18next';
import { formatDate, formatNumericDate } from './format';

/** A briefing covers a day and opens with its overview; a summary of one video is the summary text alone. */
type ExportType = 'briefing' | 'summary';

interface BriefingExportData {
  title: string;
  topicName: string;
  briefingDate: string;
  summaryHtml: string;
  contentHtml: string;
  type: ExportType;
}

/** The date arrives as a calendar day (briefing) or a timestamp (video summary); anything else stays as it is. */
function exportDate(value: string): string {
  const date = new Date(/^\d{4}-\d{2}-\d{2}$/.test(value) ? `${value}T00:00:00` : value);
  return Number.isNaN(date.getTime()) ? value : formatDate(date, i18n.language);
}

const escapeHtml = (value: string) =>
  value.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');

/**
 * Generates a full HTML document for a briefing, optimized for black and white printing.
 */
export function generateBriefingHtml({
  title,
  topicName,
  briefingDate,
  summaryHtml,
  contentHtml,
  type
}: BriefingExportData): string {
  const generationDate = formatNumericDate(new Date(), i18n.language);
  const safeTitle = escapeHtml(title);
  const openingBox = type === 'briefing'
    ? `<div class="summary-box">
        <div class="summary-title">${i18n.t('briefingDetail.executiveSummary')}</div>
        ${summaryHtml}
    </div>

    `
    : '';

  return `
<!DOCTYPE html>
<html lang="${i18n.language}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>${safeTitle}</title>
    <style>
        @page { size: A4; margin: 20mm; }
        body { 
            font-family: 'Times New Roman', Times, serif; 
            line-height: 1.5; 
            color: #000; 
            max-width: 800px; 
            margin: 0 auto; 
            padding: 0;
            background-color: #fff;
        }
        h1 { font-size: 24pt; margin-top: 0; margin-bottom: 5pt; color: #000; border-bottom: 1pt solid #000; padding-bottom: 5pt; }
        .metadata { color: #555; font-style: italic; margin-bottom: 20pt; font-size: 10pt; font-family: sans-serif; }
        .summary-box { border: 1pt solid #000; padding: 15pt; margin-bottom: 20pt; background: #fff; }
        .summary-title { font-weight: bold; margin-bottom: 5pt; font-family: sans-serif; text-transform: uppercase; font-size: 9pt; letter-spacing: 0.5pt; }
        h2 { font-size: 16pt; color: #000; margin-top: 25pt; border-bottom: 0.5pt solid #ccc; padding-bottom: 3pt; }
        p { margin-bottom: 10pt; text-align: justify; }
        ul, ol { margin-bottom: 10pt; padding-left: 20pt; }
        li { margin-bottom: 5pt; }
        hr { border: 0; border-top: 0.5pt solid #000; margin: 30pt 0; }
        .footer { text-align: center; color: #777; font-size: 8pt; margin-top: 40pt; font-family: sans-serif; border-top: 0.5pt solid #ddd; padding-top: 10pt; }
        @media print {
            body { max-width: 100%; margin: 0; }
            .no-print { display: none; }
        }
    </style>
</head>
<body>
    <h1>${safeTitle}</h1>
    <div class="metadata">
        ${i18n.t('briefingDetail.export.document.topic')}: ${escapeHtml(topicName)} | ${i18n.t('briefingDetail.export.document.date')}: ${escapeHtml(exportDate(briefingDate))}
    </div>
    
    ${openingBox}<div class="content">
        ${contentHtml}
    </div>
    
    <div class="footer">
        ${i18n.t('common.generated_by')} | ${generationDate}
    </div>
</body>
</html>`.trim();
}

/**
 * Generates Markdown content for a briefing.
 */
export function generateBriefingMarkdown({
  title,
  topicName,
  briefingDate,
  metaSummary,
  content,
  type
}: {
  title: string;
  topicName: string;
  briefingDate: string;
  metaSummary: string;
  content: string;
  type: ExportType;
}): string {
  const opening = type === 'briefing'
    ? `## ${i18n.t('briefingDetail.executiveSummary')}

${metaSummary}

`
    : '';

  return `# ${title}

**${i18n.t('briefingDetail.export.document.topic')}:** ${topicName}
**${i18n.t('briefingDetail.export.document.date')}:** ${exportDate(briefingDate)}

${opening}---

${content}`.trim();
}
