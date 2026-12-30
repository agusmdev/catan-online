/**
 * The paintings of the 3D table that are files of their own: cards, awards and resources, each in
 * two sizes (docs/ART3D.md). `width` is that of the small one. Give the `<img>` its `sizes` too.
 */
export const painting = (name: string, width: number) => ({
  src: `/assets3d/art/${name}@1x.webp`,
  srcSet: `/assets3d/art/${name}@1x.webp ${width}w, /assets3d/art/${name}@2x.webp ${width * 2}w`,
})
