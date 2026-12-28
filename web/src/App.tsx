import { useRef, useState } from 'react'
import { fetchCategories, fetchProducts, searchByImage } from './api'
import PhotoSearch from './components/PhotoSearch'
import ProductCard from './components/ProductCard'
import { useApi } from './hooks/useApi'

const PAGE_SIZE = 24
const RESULT_COUNT = 8

type Photo = { id: number; file: File; url: string }

const badge = {
  good: 'bg-green-100 text-green-800',
  weak: 'bg-amber-100 text-amber-800',
  none: 'bg-gray-100 text-gray-700',
} as const
const badgeText = { good: 'Good match', weak: 'Weak match', none: 'No match' } as const

export default function App() {
  const [category, setCategory] = useState<string | null>(null)
  const [page, setPage] = useState(1)
  const [photo, setPhoto] = useState<Photo | null>(null)
  const photoCounter = useRef(0)

  const categories = useApi('categories', (signal) => fetchCategories(signal))
  const products = useApi(`products:${category ?? 'all'}:${page}`, (signal) =>
    fetchProducts(PAGE_SIZE, (page - 1) * PAGE_SIZE, category, signal),
  )
  const search = useApi(`search:${photo?.id ?? 0}`, (signal) =>
    photo ? searchByImage(photo.file, RESULT_COUNT, signal) : Promise.resolve(null),
  )

  const total = products.data?.total ?? 0
  const lastPage = Math.max(1, Math.ceil(total / PAGE_SIZE))

  function pickCategory(name: string | null) {
    setCategory(name)
    setPage(1)
  }

  function pickPhoto(file: File) {
    if (photo) URL.revokeObjectURL(photo.url)
    photoCounter.current += 1
    setPhoto({ id: photoCounter.current, file, url: URL.createObjectURL(file) })
  }

  function clearPhoto() {
    if (photo) URL.revokeObjectURL(photo.url)
    setPhoto(null)
  }

  const result = search.data

  return (
    <div className="min-h-screen bg-gray-50 text-gray-900">
      <header className="border-b border-gray-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4">
          <h1 className="text-xl font-bold text-indigo-600">SnapShop</h1>
          <p className="text-sm text-gray-500">Search products by photo</p>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-6">
        <PhotoSearch onPick={pickPhoto} busy={photo !== null && search.loading} />

        {photo && (
          <section aria-live="polite" className="mb-8 rounded-2xl bg-white p-4 ring-1 ring-gray-200">
            <div className="flex items-start gap-4">
              <img src={photo.url} alt="Your photo" className="h-28 w-28 shrink-0 rounded-lg object-cover" />
              <div className="flex-1">
                <h2 className="text-lg font-semibold">Results for your photo</h2>
                {search.loading && <p className="mt-2 text-sm text-gray-500">Searching with AI...</p>}
                {!search.loading && search.error && (
                  <p className="mt-2 text-sm text-red-700">
                    {search.error}{' '}
                    <button onClick={search.reload} className="font-semibold underline">
                      Try again
                    </button>
                  </p>
                )}
                {!search.loading && result && (
                  <>
                    <p className="mt-2">
                      <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${badge[result.match]}`}>
                        {badgeText[result.match]}
                      </span>
                    </p>
                    <p className="mt-2 text-sm text-gray-700">{result.message}</p>
                    <p className="mt-1 text-xs text-gray-400">
                      Searched 2,000 products in {Math.round(result.tookMs)} ms on the {result.device.toUpperCase()}
                    </p>
                  </>
                )}
              </div>
              <button onClick={clearPhoto} className="text-sm font-medium text-gray-500 hover:text-gray-800">
                Clear
              </button>
            </div>
            {!search.loading && result && result.results.length > 0 && (
              <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-4 md:grid-cols-4 lg:grid-cols-8">
                {result.results.map((p) => (
                  <ProductCard key={p.id} product={p} />
                ))}
              </div>
            )}
          </section>
        )}

        <h2 className="mb-3 text-lg font-semibold">All products</h2>
        <div className="mb-5 flex flex-wrap gap-2">
          <button
            onClick={() => pickCategory(null)}
            className={`rounded-full px-3 py-1 text-sm ${category === null ? 'bg-indigo-600 text-white' : 'bg-white text-gray-700 ring-1 ring-gray-200'}`}
          >
            All
          </button>
          {categories.data?.slice(0, 10).map((c) => (
            <button
              key={c.name}
              onClick={() => pickCategory(c.name)}
              className={`rounded-full px-3 py-1 text-sm ${category === c.name ? 'bg-indigo-600 text-white' : 'bg-white text-gray-700 ring-1 ring-gray-200'}`}
            >
              {c.name} ({c.count})
            </button>
          ))}
        </div>

        {products.error && (
          <div className="rounded-lg bg-red-50 p-4 text-sm text-red-700">
            {products.error}{' '}
            <button onClick={products.reload} className="font-semibold underline">
              Try again
            </button>
          </div>
        )}

        {products.loading && !products.data && <p className="text-sm text-gray-500">Loading products...</p>}

        {products.data && (
          <>
            <p className="mb-3 text-sm text-gray-500">{total} products</p>
            <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6">
              {products.data.items.map((p) => (
                <ProductCard key={p.id} product={p} />
              ))}
            </div>
            <div className="mt-6 flex items-center justify-center gap-3 text-sm">
              <button
                disabled={page <= 1}
                onClick={() => setPage(page - 1)}
                className="rounded-lg bg-white px-3 py-1.5 ring-1 ring-gray-200 disabled:opacity-40"
              >
                Previous
              </button>
              <span>
                Page {page} of {lastPage}
              </span>
              <button
                disabled={page >= lastPage}
                onClick={() => setPage(page + 1)}
                className="rounded-lg bg-white px-3 py-1.5 ring-1 ring-gray-200 disabled:opacity-40"
              >
                Next
              </button>
            </div>
          </>
        )}
      </main>
    </div>
  )
}
