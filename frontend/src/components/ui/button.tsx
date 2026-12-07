import * as React from 'react';
import { Slot } from '@radix-ui/react-slot';
import { cva, type VariantProps } from 'class-variance-authority';
import { cn } from '../../lib/utils';

/**
 * Evergreen button: pill shape, Montserrat letter-spaced uppercase label, a short press scale.
 * `tile` is a rounded selectable card-like choice (mood, feedback type, plan); mark the
 * selected one with aria-pressed. `tab` is a pill segment for toggles that are not Radix tabs.
 */
const buttonVariants = cva(
  'inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-full font-label text-[11px] font-semibold uppercase tracking-[0.24em] transition-[color,background-color,border-color,box-shadow,transform] duration-200 ease-out-soft active:scale-[0.97] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background disabled:pointer-events-none disabled:opacity-50 [&_svg]:pointer-events-none [&_svg]:shrink-0 [&_svg:not([class*=w-])]:size-4',
  {
    variants: {
      variant: {
        default: 'bg-primary text-primary-foreground hover:bg-primary-hover',
        destructive: 'bg-destructive text-destructive-foreground hover:bg-destructive/90',
        outline: 'border border-input bg-transparent text-foreground hover:bg-accent hover:text-accent-foreground aria-pressed:border-foreground aria-pressed:bg-accent',
        secondary: 'bg-secondary text-secondary-foreground hover:bg-secondary/70',
        ghost: 'text-foreground hover:bg-accent hover:text-accent-foreground',
        link: 'h-auto px-0 text-gold underline-offset-4 hover:underline',
        tab: 'text-muted-foreground hover:bg-accent hover:text-foreground aria-pressed:bg-secondary aria-pressed:text-foreground aria-pressed:shadow-sm aria-selected:bg-secondary aria-selected:text-foreground',
        tile: 'h-auto whitespace-normal rounded-xl border border-border bg-card p-4 text-left font-sans text-sm font-normal normal-case tracking-normal text-card-foreground hover:-translate-y-0.5 hover:border-input hover:bg-accent hover:shadow-md active:translate-y-0 aria-pressed:border-gold aria-pressed:bg-accent aria-pressed:ring-1 aria-pressed:ring-gold',
      },
      size: {
        default: 'h-11 px-6',
        sm: 'h-9 px-4',
        lg: 'h-12 px-8',
        icon: 'h-11 w-11 p-0',
      },
    },
    compoundVariants: [
      { variant: 'tile', class: 'h-auto px-4' },
      { variant: 'link', class: 'h-auto px-0' },
    ],
    defaultVariants: { variant: 'default', size: 'default' },
  }
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {
  asChild?: boolean;
}

const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, asChild = false, type, ...props }, ref) => {
    const Comp = asChild ? Slot : 'button';
    return (
      <Comp
        data-slot="button"
        className={cn(buttonVariants({ variant, size, className }))}
        ref={ref}
        {...(asChild ? {} : { type: type ?? 'button' })}
        {...props}
      />
    );
  }
);
Button.displayName = 'Button';

export { Button, buttonVariants };
