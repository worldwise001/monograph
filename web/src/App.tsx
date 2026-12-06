import { NavLink, Route, Routes } from "react-router-dom";

import { GraphPage } from "./pages/GraphPage";
import { LibraryPage } from "./pages/LibraryPage";
import { PaperPage } from "./pages/PaperPage";
import { SearchPage } from "./pages/SearchPage";

/** Page shell: navigation and the routed page. */
export function App() {
  return (
    <>
      <header>
        <span className="brand">monograph</span>
        <nav>
          <NavLink to="/" end>
            Library
          </NavLink>
          <NavLink to="/graph">Graph</NavLink>
          <NavLink to="/search">Search</NavLink>
        </nav>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<LibraryPage />} />
          <Route path="/papers/:id" element={<PaperPage />} />
          <Route path="/graph" element={<GraphPage />} />
          <Route path="/search" element={<SearchPage />} />
          <Route path="*" element={<p>Nothing here.</p>} />
        </Routes>
      </main>
    </>
  );
}
