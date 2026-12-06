import { Route, Routes } from "react-router-dom";
import AppLayout from "./layouts/AppLayout";
import Overview from "./pages/Overview";
import ComingNext from "./pages/ComingNext";
import Profile from "./pages/Profile";
import Discover from "./pages/Discover";
import FounderDetail from "./pages/FounderDetail";
import Saved from "./pages/Saved";
import Studio from "./pages/Studio";
import Tracker from "./pages/Tracker";
import OutreachDetail from "./pages/OutreachDetail";
import Settings from "./pages/Settings";

export default function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route index element={<Overview />} />
        <Route path="profile" element={<Profile />} />
        <Route path="discover" element={<Discover />} />
        <Route path="founders/:id" element={<FounderDetail />} />
        <Route path="saved" element={<Saved />} />
        <Route path="studio" element={<Studio />} />
        <Route path="tracker" element={<Tracker />} />
        <Route path="tracker/:id" element={<OutreachDetail />} />
        <Route path="settings" element={<Settings />} />
        <Route path="*" element={<ComingNext title="Page not found" phase={1} blurb="Use the sidebar to get back on track." />} />
      </Route>
    </Routes>
  );
}
