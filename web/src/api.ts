// In development the Vite proxy forwards /api and /images to the API, so BASE is empty.
// When the site is deployed, set VITE_API_URL to the real API address.
const BASE: string = import.meta.env.VITE_API_URL ?? ''

export type Product = {
  id: string
  masterCategory: string
  subCategory: string
  gender: string
  imageUrl: string
  score?: number
}

export type ProductPage = { total: number; items: Product[] }
export type Category = { name: string; count: number }

export type SearchResponse = {
  tookMs: number
  device: string
  match: 'good' | 'weak' | 'none'
  message: string
  bestScore: number
  otherProbability: number
  results: Product[]
}

export function imageSrc(product: Product): string {
  return BASE + product.imageUrl
}

// Calls the API and turns a network failure into a message a beginner can understand.
async function request(path: string, init?: RequestInit): Promise<Response> {
  let res: Response
  try {
    res = await fetch(BASE + path, init)
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') throw err
    throw new Error('Cannot reach the API. Is run-api.bat running?', { cause: err })
  }
  if (!res.ok) {
    let message = `The API answered with an error (${res.status}).`
    try {
      const body = (await res.json()) as { detail?: unknown }
      if (typeof body.detail === 'string') message = body.detail
    } catch {
      // the answer was not JSON: keep the default message
    }
    throw new Error(message)
  }
  return res
}

async function getJson<T>(path: string, signal?: AbortSignal): Promise<T> {
  const res = await request(path, { signal })
  return (await res.json()) as T
}

export function fetchCategories(signal?: AbortSignal) {
  return getJson<Category[]>('/api/categories', signal)
}

export function fetchProducts(limit: number, offset: number, category: string | null, signal?: AbortSignal) {
  const params = new URLSearchParams({ limit: String(limit), offset: String(offset) })
  if (category) params.set('category', category)
  return getJson<ProductPage>(`/api/products?${params}`, signal)
}

export async function searchByImage(file: File, limit: number, signal?: AbortSignal): Promise<SearchResponse> {
  const form = new FormData()
  form.append('file', file)
  const res = await request(`/api/search/image?limit=${limit}`, { method: 'POST', body: form, signal })
  return (await res.json()) as SearchResponse
}
