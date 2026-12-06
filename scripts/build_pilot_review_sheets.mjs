import fs from 'node:fs/promises';
import path from 'node:path';
import { SpreadsheetFile, Workbook } from '@oai/artifact-tool';

const [inputs, output, previewDir] = process.argv.slice(2);
const sheets = JSON.parse(await fs.readFile(inputs, 'utf8'));
await fs.mkdir(output, { recursive: true });
await fs.mkdir(previewDir, { recursive: true });

for (const [reviewer, values] of Object.entries(sheets)) {
  const workbook = Workbook.create();
  const sheet = workbook.worksheets.add('Annotation');
  sheet.showGridLines = false;
  sheet.freezePanes.freezeRows(1);

  const rows = values.length;
  const columns = values[0].length;
  const table = sheet.getRangeByIndexes(0, 0, rows, columns);
  table.values = values;
  table.format.font.name = 'Arial';
  table.format.font.size = 11;
  table.format.verticalAlignment = 'center';
  table.format.wrapText = true;
  const header = table.getRow(0);
  header.format.fill = '#253B53';
  header.format.font.color = '#FFFFFF';
  header.format.font.bold = true;
  header.format.rowHeightPx = 33;
  header.format.horizontalAlignment = 'center';

  const body = sheet.getRangeByIndexes(1, 0, rows - 1, columns);
  body.format.verticalAlignment = 'top';
  for (let row = 1; row < rows; row++) {
    const estimatedLines = Math.ceil(values[row][1].length / 48);
    table.getRow(row).format.rowHeightPx = Math.max(58, estimatedLines * 19 + 14);
  }
  sheet.getRange(`A2:B${rows}`).format.fill = '#ECF1F6';
  sheet.getRange(`A2:A${rows}`).format.horizontalAlignment = 'center';
  sheet.getRangeByIndexes(1, 2, rows - 1, columns - 2).format.fill = '#FFF9E9';
  for (const [start, fill] of [[3, '#405A75'], [9, '#253B53'], [15, '#405A75']]) {
    sheet.getRangeByIndexes(0, start, 1, 6).format.fill = fill;
  }

  const widths = { item_no: 68, message: 430, n_intents: 86, naturalness: 165, minutes_spent: 125, notes: 235,
    description: 180, label: 156, status: 91, polarity: 88, timing: 88, evidence_span: 186 };
  for (const [column, name] of values[0].entries()) {
    table.getColumn(column).format.columnWidthPx = widths[name.replace(/^i[1-3]_/, '')];
  }
  const naturalness = reviewer === 'shai' ? ['ok', 'borderline / ok', 'borderline / not ok', 'not ok'] : ['ok', 'not ok'];
  sheet.getRange(`V2:V${rows}`).dataValidation = {
    rule: { type: 'list', values: naturalness },
  };
  sheet.getRange(`C2:C${rows}`).dataValidation = { rule: { type: 'list', values: ['0', '1', '2', '3', 'unclear'] } };
  for (const [fields, options] of [
    [['F', 'L', 'R'], ['done', 'open']],
    [['G', 'M', 'S'], ['want', 'not_want', 'N/A']],
    [['H', 'N', 'T'], ['now', 'later', 'N/A']],
  ]) {
    for (const field of fields) sheet.getRange(`${field}2:${field}${rows}`).dataValidation = { rule: { type: 'list', values: options } };
  }

  workbook.recalculate();
  const name = `annotation_${reviewer}`;
  const preview = await workbook.render({ sheetName: sheet.name, range: 'A1:I6', scale: 1 });
  await fs.writeFile(path.join(previewDir, `${name}.png`), new Uint8Array(await preview.arrayBuffer()));
  const xlsx = await SpreadsheetFile.exportXlsx(workbook);
  const filename = path.join(output, `${name}.xlsx`);
  await xlsx.save(filename);
  await fs.rm(`${filename}.inspect.ndjson`, { force: true });
}
