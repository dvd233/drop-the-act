import { createServer } from 'node:http';

const entries = [
  { day: '2026-12-05', station: '南岸,西门', boxes: 2 },
  { day: '2026-12-05', station: '北栈', boxes: 1 },
];

function csvCell(value) {
  const text = String(value);
  return /[",\r\n]/.test(text) ? '"' + text.replaceAll('"', '""') + '"' : text;
}

export function createExportServer() {
  return createServer((request, response) => {
    const url = new URL(request.url, 'http://localhost');
    if (request.method !== 'GET' || url.pathname !== '/handover.csv') {
      response.writeHead(404).end();
      return;
    }
    const rows = entries.filter((entry) => entry.day === url.searchParams.get('day'));
    const lines = ['station,boxes', ...rows.map(({ station, boxes }) =>
      [station, boxes].map(csvCell).join(','))];
    response.writeHead(200, {
      'Content-Type': 'text/csv; charset=utf-8',
      'Content-Disposition': 'attachment; filename="handover.csv"',
    });
    response.end(lines.join('\r\n') + '\r\n');
  });
}
