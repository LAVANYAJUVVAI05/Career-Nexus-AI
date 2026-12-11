import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { ThemeProvider } from '@/context/ThemeContext';
import { LandingPage } from '@/pages/LandingPage';

describe('Career Nexus AI Landing Page', () => {
  it('renders brand headline, tagline, and primary CTAs', () => {
    render(
      <ThemeProvider>
        <MemoryRouter>
          <LandingPage />
        </MemoryRouter>
      </ThemeProvider>
    );

    expect(screen.getAllByText(/Career Nexus AI/i).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/Your Skills\. Your Potential\./i).length).toBeGreaterThan(0);
    expect(screen.getByRole('link', { name: /Get Started Free/i })).toBeInTheDocument();
    expect(screen.getByText(/How Career Nexus AI Works/i)).toBeInTheDocument();
    expect(screen.getByText(/Intelligent Adaptive Skill Assessment/i)).toBeInTheDocument();
  });
});
