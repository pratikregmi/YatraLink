export type Block = { type: 'heading'; text: string } | { type: 'list'; items: string[] } | { type: 'paragraph'; text: string }

/** Splits story text into blocks: "## " headings, "- " bullet lists, and paragraphs. */
export function parseBody(body: string): Block[] {
  const blocks: Block[] = []
  for (const chunk of body.replace(/\r\n/g, '\n').split(/\n\s*\n/)) {
    const lines = chunk.split('\n').map((line) => line.trim()).filter(Boolean)
    let paragraph: string[] = []
    let list: string[] = []
    const flush = () => {
      if (paragraph.length) blocks.push({ type: 'paragraph', text: paragraph.join(' ') })
      if (list.length) blocks.push({ type: 'list', items: list })
      paragraph = []
      list = []
    }
    for (const line of lines) {
      if (line.startsWith('## ') || line.startsWith('# ')) {
        flush()
        blocks.push({ type: 'heading', text: line.replace(/^#+\s*/, '') })
      } else if (/^[-*•]\s+/.test(line)) {
        if (paragraph.length) {
          blocks.push({ type: 'paragraph', text: paragraph.join(' ') })
          paragraph = []
        }
        list.push(line.replace(/^[-*•]\s+/, ''))
      } else {
        if (list.length) {
          blocks.push({ type: 'list', items: list })
          list = []
        }
        paragraph.push(line)
      }
    }
    flush()
  }
  return blocks
}

/** True when the summary is just the opening words of the body (an auto summary), so showing it as a lede would repeat the text. */
export function summaryRepeatsBody(summary: string, body: string): boolean {
  const words = (text: string) => text.toLowerCase().replace(/[^\p{L}\p{N}\s]/gu, ' ').split(/\s+/).filter(Boolean)
  const lead = words(summary)
  if (lead.length === 0) return true
  const opening = words(body.split('\n').filter((line) => !line.trim().startsWith('#')).join(' ')).slice(0, lead.length)
  return lead.slice(0, -1).every((word, index) => word === opening[index])
}
