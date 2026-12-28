import { imageSrc, type Product } from '../api'

export default function ProductCard({ product }: { product: Product }) {
  return (
    <article className="overflow-hidden rounded-xl border border-gray-200 bg-white">
      <div className="aspect-square bg-gray-50">
        <img
          src={imageSrc(product)}
          alt={`${product.subCategory} for ${product.gender}`}
          loading="lazy"
          className="h-full w-full object-contain p-2"
        />
      </div>
      <div className="p-3">
        <p className="text-sm font-semibold text-gray-900">{product.subCategory}</p>
        <p className="text-xs text-gray-500">
          {product.gender} &middot; #{product.id}
        </p>
        {product.score !== undefined && (
          <p className="mt-1 text-xs font-medium text-indigo-600">Match {Math.round(product.score * 100)}%</p>
        )}
      </div>
    </article>
  )
}
