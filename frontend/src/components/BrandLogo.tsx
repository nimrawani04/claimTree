interface LogoProps {
  size?: number
  className?: string
}

/**
 * Minimal typographic ClaimTrace monogram mark (no decorative burst or diamond shapes).
 * Swap this component when the final custom logo is provided.
 */
export function BrandLogo({ size = 28, className = '' }: LogoProps) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 28 28"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-label="ClaimTrace"
    >
      <rect width="28" height="28" rx="6" fill="#141514" />
      <path d="M8 14H20" stroke="#F4F4F0" strokeWidth="2.2" strokeLinecap="round" />
      <path d="M14 8L20 14L14 20" stroke="#8AA899" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}
