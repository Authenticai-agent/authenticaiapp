import * as React from 'react';
import { cn } from '../../lib/utils';

/** Evergreen field: thin outline, rounded, transparent fill, serif italic placeholder. */
export const fieldClasses =
  'flex w-full rounded-xl border border-input bg-transparent px-4 py-2 text-base text-foreground transition-[border-color,box-shadow] duration-200 placeholder:font-display placeholder:text-lg placeholder:italic placeholder:text-muted-foreground focus-visible:border-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background disabled:cursor-not-allowed disabled:opacity-50';

const Input = React.forwardRef<HTMLInputElement, React.InputHTMLAttributes<HTMLInputElement>>(
  ({ className, type, ...props }, ref) => (
    <input
      type={type}
      data-slot="input"
      className={cn(fieldClasses, 'h-11 rounded-full file:border-0 file:bg-transparent file:text-sm file:font-medium', className)}
      ref={ref}
      {...props}
    />
  )
);
Input.displayName = 'Input';

export { Input };
