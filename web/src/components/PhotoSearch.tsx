import { useRef, useState } from 'react'

export const MAX_UPLOAD_BYTES = 5 * 1024 * 1024 // same limit as the API: 5 MB

type Props = { onPick: (file: File) => void; busy: boolean }

export default function PhotoSearch({ onPick, busy }: Props) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [dragging, setDragging] = useState(false)
  const [problem, setProblem] = useState<string | null>(null)

  function handle(file: File | undefined) {
    if (!file) return
    if (!file.type.startsWith('image/')) {
      setProblem('Please choose an image file (jpg, png or webp).')
      return
    }
    if (file.size > MAX_UPLOAD_BYTES) {
      setProblem('This image is too big. The maximum is 5 MB.')
      return
    }
    setProblem(null)
    onPick(file)
  }

  return (
    <section className="mb-6">
      <div
        onDragOver={(e) => {
          e.preventDefault()
          setDragging(true)
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault()
          setDragging(false)
          handle(e.dataTransfer.files[0])
        }}
        className={`flex flex-col items-center gap-2 rounded-2xl border-2 border-dashed p-6 text-center ${
          dragging ? 'border-indigo-500 bg-indigo-50' : 'border-gray-300 bg-white'
        }`}
      >
        <p className="text-sm text-gray-600">Drop a photo here to find similar products, or</p>
        <button
          type="button"
          disabled={busy}
          onClick={() => inputRef.current?.click()}
          className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
        >
          Search by photo
        </button>
        <input
          ref={inputRef}
          type="file"
          accept="image/*"
          aria-label="Choose a photo to search with"
          className="hidden"
          onChange={(e) => {
            handle(e.target.files?.[0])
            e.target.value = '' // lets you pick the same photo again
          }}
        />
        <p className="text-xs text-gray-400">jpg, png or webp, up to 5 MB. Your photo is not saved.</p>
      </div>
      {problem && (
        <p role="alert" className="mt-2 text-sm text-red-600">
          {problem}
        </p>
      )}
    </section>
  )
}
