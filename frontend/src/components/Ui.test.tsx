import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import { EmptyState, StatusBadge } from './Ui';

describe('shared dashboard states', () => {
  it('renders API-backed empty-state copy', () => {
    render(<EmptyState title="No hospitals" detail="No records returned." />);
    expect(screen.getByText('No hospitals')).toBeInTheDocument();
    expect(screen.getByText('No records returned.')).toBeInTheDocument();
  });

  it('distinguishes active and inactive organization states', () => {
    const { rerender } = render(<StatusBadge active />);
    expect(screen.getByText('Active')).toBeInTheDocument();
    rerender(<StatusBadge active={false} />);
    expect(screen.getByText('Inactive')).toBeInTheDocument();
  });
});
