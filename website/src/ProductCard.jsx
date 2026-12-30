// ProductCard.jsx - one piece of clothing: photo, store, name and price.
// "children" is whatever button we put inside the card.
export default function ProductCard({ product, owned, children }) {
  const photo = (
    <>
      <img src={product.image} alt={product.name} loading="lazy" />
      {product.store && <span className="tag">{product.store}</span>}
      {owned && <span className="tag owned">In your closet</span>}
    </>
  );

  return (
    <article className="product">
      {product.link?.startsWith("http") ? (
        <a className="photo" href={product.link} target="_blank" rel="noreferrer">{photo}</a>
      ) : (
        <div className="photo">{photo}</div>
      )}
      <div className="product-info">
        {product.role && <span className="muted">{product.role}</span>}
        <span className="product-name" title={product.name}>{product.name}</span>
        <span className="price">{product.price}</span>
        {children}
      </div>
    </article>
  );
}
