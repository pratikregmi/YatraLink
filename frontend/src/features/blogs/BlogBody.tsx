import type { ReactNode } from 'react'

import { parseBody } from './body'

/** Renders story text as plain React elements (never as HTML), so stories cannot inject markup. */
export function BlogBody({ body, className = 'blog-body' }: { body: string; className?: string }): ReactNode {
  return (
    <div className={className}>
      {parseBody(body).map((block, index) => {
        if (block.type === 'heading') return <h2 key={index}>{block.text}</h2>
        if (block.type === 'list') {
          return (
            <ul key={index}>
              {block.items.map((item, itemIndex) => <li key={itemIndex}>{item}</li>)}
            </ul>
          )
        }
        return <p key={index}>{block.text}</p>
      })}
    </div>
  )
}
