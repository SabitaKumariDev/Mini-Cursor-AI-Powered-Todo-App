import React from 'react'

type Props = { files: string[], onSelect: (p: string) => void }
export default function FileTree({ files, onSelect }: Props) {
  return (
    <div>
      <h3>Files</h3>
      <div className='small' style={{margin:'6px 0 10px'}}>Click a file to preview</div>
      {files.length === 0 && <div className='small'>No files yet</div>}
      <div>
        {files.map(p => <div key={p} className='file' onClick={() => onSelect(p)}>{p}</div>)}
      </div>
    </div>
  )
}
