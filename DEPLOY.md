# Deploy to GitHub Pages

1. Create a public GitHub repo named `portfolio` (or `<username>.github.io` for a root URL).
2. Copy `site/index.html` to the repo root and the five project folders next to it.
   Add your resume as `resume.pdf`.
3. In `index.html`, replace `YOUR-GITHUB-USERNAME` and `YOUR-LINKEDIN`.
4. Push, then Settings > Pages > Source: "Deploy from a branch", branch `main`, folder `/ (root)`.
5. Site goes live at https://<username>.github.io/portfolio/

Before pushing, check the Project 5 file: it still has TODO placeholders (name, numbers, AI link).
Never commit `.env` files or keys.
