import { useState, type ReactNode } from 'react';
import { useQuery } from '@tanstack/react-query';
import { z } from '../../shared/api/validation-policy';
import { Image, Package, ShieldCheck } from 'lucide-react';
import { useRuntime, useScope } from '../../app/context';
import {
  approvedMediaUrl,
  creativeSchema,
  productSchema,
  type ProductSummary,
  type CreativeSummary,
} from './contracts';
import { EmptyState, ErrorState, Notice, PageSkeleton } from '../../shared/ui/components';
export function CatalogSelectors({
  selectedProductId,
  selectedCreativeId,
  onProduct,
  onCreative,
}: {
  selectedProductId?: string | null;
  selectedCreativeId?: string;
  onProduct?(value: ProductSummary): void;
  onCreative?(value: CreativeSummary): void;
} = {}) {
  const { identity } = useRuntime();
  const scope = useScope();
  const bridge = identity.host?.catalog;
  const [internalSelected, setSelected] = useState<string | null>(null);
  const selected = selectedProductId === undefined ? internalSelected : selectedProductId;
  const products = useQuery({
    queryKey: [...scope, 'host-products'],
    enabled: !!bridge,
    queryFn: async ({ signal }) =>
      z.array(productSchema).parse(await bridge!.listProducts({ signal })),
  });
  const creatives = useQuery({
    queryKey: [...scope, 'host-creatives', selected],
    enabled: !!bridge && !!selected,
    queryFn: async ({ signal }) =>
      z.array(creativeSchema).parse(await bridge!.listCreatives({ productId: selected!, signal })),
  });
  if (!bridge)
    return (
      <Notice title="Product and creative selection needs platform access">
        Your platform administrator can connect the seller-scoped catalog, stock and Content Hub
        selectors. No internal service credentials are requested here.
      </Notice>
    );
  return (
    <div className="selector-workspace">
      <h2>Authorized products</h2>
      {products.isPending ? (
        <PageSkeleton label="Loading platform products" />
      ) : products.isError ? (
        <ErrorState
          error={products.error}
          retry={() => {
            void products.refetch();
          }}
        />
      ) : !products.data?.length ? (
        <EmptyState title="No products available" icon={<Package />}>
          Your platform returned no authorized products.
        </EmptyState>
      ) : (
        <div className="product-grid">
          {products.data.map((product) => {
            const image = approvedMediaUrl(product.thumbnailUrl, bridge.approvedMediaOrigins);
            return (
              <button
                type="button"
                className={`product-choice ${selected === product.productId ? 'selected' : ''}`}
                aria-pressed={selected === product.productId}
                key={product.productId}
                onClick={() => {
                  setSelected(product.productId);
                  onProduct?.(product);
                }}
              >
                {image ? (
                  <MediaPreview
                    src={image}
                    alt=""
                    fallback={
                      <span className="product-placeholder">
                        <Package aria-hidden="true" />
                      </span>
                    }
                  />
                ) : (
                  <span className="product-placeholder">
                    <Package aria-hidden="true" />
                  </span>
                )}
                <span>
                  <strong>{product.title}</strong>
                  <small>
                    {product.availableUnits === null
                      ? 'Stock not reported'
                      : `${product.availableUnits} units reported`}
                  </small>
                  {product.grossMarginPct !== null && (
                    <small>Reported gross margin: {product.grossMarginPct}%</small>
                  )}
                </span>
              </button>
            );
          })}
        </div>
      )}
      {selected && (
        <div className="section-gap">
          <h2>Available creatives</h2>
          {creatives.isPending ? (
            <PageSkeleton label="Loading platform creatives" />
          ) : creatives.isError ? (
            <ErrorState
              error={creatives.error}
              retry={() => {
                void creatives.refetch();
              }}
            />
          ) : !creatives.data?.length ? (
            <EmptyState title="No creative metadata available" icon={<Image />}>
              Your platform returned no creatives for this product.
            </EmptyState>
          ) : (
            <div className="creative-grid">
              {creatives.data
                .filter((item) => item.productId === selected)
                .map((creative) => {
                  const media = approvedMediaUrl(creative.mediaUrl, bridge.approvedMediaOrigins);
                  return (
                    <article className="creative-preview" key={creative.creativeId}>
                      {media ? (
                        <MediaPreview
                          src={media}
                          alt={`Creative preview: ${creative.title}`}
                          fallback={
                            <div className="product-placeholder">
                              <Image aria-hidden="true" />
                              <span>Preview unavailable</span>
                            </div>
                          }
                        />
                      ) : (
                        <div className="product-placeholder">
                          <Image aria-hidden="true" />
                          <span>Preview unavailable</span>
                        </div>
                      )}
                      <h3>{creative.title}</h3>
                      <p className="muted">{creative.status}</p>
                      {onCreative && (
                        <button
                          type="button"
                          className="button button-secondary"
                          aria-pressed={selectedCreativeId === creative.creativeId}
                          onClick={() => onCreative(creative)}
                        >
                          {selectedCreativeId === creative.creativeId
                            ? 'Selected creative'
                            : 'Choose creative'}
                        </button>
                      )}
                    </article>
                  );
                })}
            </div>
          )}
        </div>
      )}
      <p className="fine-print">
        <ShieldCheck size={15} />
        Selection metadata informs this view; final eligibility is decided by the backend.
      </p>
    </div>
  );
}

export function MediaPreview({
  src,
  alt,
  fallback,
}: {
  src: string;
  alt: string;
  fallback: ReactNode;
}) {
  const [failed, setFailed] = useState<string | null>(null);
  return failed === src ? (
    fallback
  ) : (
    <img
      src={src}
      alt={alt}
      loading="lazy"
      referrerPolicy="no-referrer"
      onError={() => setFailed(src)}
    />
  );
}
