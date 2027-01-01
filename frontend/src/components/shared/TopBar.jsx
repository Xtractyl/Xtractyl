//src/components/shared/TopBar.jsx
import logo from "../../assets/xtractyl_corporate_without_date_no_bg.png";
import { ChevronRight } from "lucide-react";
import { Link, NavLink } from "react-router-dom";

export default function TopBar() {
  return (
    <header className="shadow-md">
      {/* Branding Line */}
      <div className="bg-xtractyl-green px-8 flex items-center space-x-3 shadow-md hover:brightness-110 transition cursor-pointer">
        <Link to="/aboutpage">
          <img src={logo} alt="Xtractyl Logo" className="h-32 w-auto cursor-pointer" />
        </Link>
      </div>

      <div className="px-8 py-4 bg-xtractyl-lightgreen">
        <nav className="text-xtractyl-outline/70 py-6 flex items-center justify-center space-x-6">
          <div className="flex flex-col items-stretch text-center space-y-2">
            <NavLink
              to="/"
              className={({ isActive }) =>
                `text-lg px-6 py-3 rounded-xl font-medium transition
              ${isActive ? "bg-xtractyl-green text-xtractyl-white" : "text-xtractyl-outline/70 hover:bg-xtractyl-offwhite/40"}`
              }
            >
              Import PDFs
            </NavLink>
            <NavLink
              to="/fhir"
              className={({ isActive }) =>
                `text-lg px-6 py-3 rounded-xl font-medium transition
              ${isActive ? "bg-xtractyl-green text-xtractyl-white" : "text-xtractyl-outline/70 hover:bg-xtractyl-offwhite/40"}`
              }
            >
              Import FHIR
            </NavLink>
          </div>

          <ChevronRight className="text-xtractyl-outline/40 w-5 h-5" />

          <NavLink
            to="/project"
            className={({ isActive }) =>
              `text-lg px-6 py-3 rounded-xl font-medium transition
            ${isActive ? "bg-xtractyl-green text-xtractyl-white" : "text-xtractyl-outline/70 hover:bg-xtractyl-offwhite/40"}`
            }
          >
            Create Labelstudio Project
          </NavLink>

          <ChevronRight className="text-xtractyl-outline/40 w-5 h-5" />

          <NavLink
            to="/tasks"
            className={({ isActive }) =>
              `text-lg px-6 py-3 rounded-xl font-medium transition
            ${isActive ? "bg-xtractyl-green text-xtractyl-white" : "text-xtractyl-outline/70 hover:bg-xtractyl-offwhite/40"}`
            }
          >
            Upload in Labelstudio Project
          </NavLink>

          <ChevronRight className="text-xtractyl-outline/40 w-5 h-5" />

          <NavLink
            to="/prelabelling"
            className={({ isActive }) =>
              `text-lg px-6 py-3 rounded-xl font-medium transition
            ${isActive ? "bg-xtractyl-green text-xtractyl-white" : "text-xtractyl-outline/70 hover:bg-xtractyl-offwhite/40"}`
            }
          >
            Start AI
          </NavLink>

          <ChevronRight className="text-xtractyl-outline/40 w-5 h-5" />

          <NavLink
            to="/review"
            className={({ isActive }) =>
              `text-lg px-6 py-3 rounded-xl font-medium transition
            ${isActive ? "bg-xtractyl-green text-xtractyl-white" : "text-xtractyl-outline/70 hover:bg-xtractyl-offwhite/40"}`
            }
          >
            Review AI
          </NavLink>

          <ChevronRight className="text-xtractyl-outline/40 w-5 h-5" />

          <NavLink
            to="/results"
            className={({ isActive }) =>
              `text-lg px-6 py-3 rounded-xl font-medium transition
            ${isActive ? "bg-xtractyl-green text-xtractyl-white" : "text-xtractyl-outline/70 hover:bg-xtractyl-offwhite/40"}`
            }
          >
            Get Results
          </NavLink>

          <ChevronRight className="text-xtractyl-outline/40 w-5 h-5" />

          <NavLink
            to="/evaluate"
            className={({ isActive }) =>
              `text-lg px-6 py-3 rounded-xl font-medium transition
            ${isActive ? "bg-xtractyl-green text-xtractyl-white" : "text-xtractyl-outline/70 hover:bg-xtractyl-offwhite/40"}`
            }
          >
            Evaluate AI
          </NavLink>

          <ChevronRight className="text-xtractyl-outline/40 w-5 h-5" />

          <NavLink
            to="/evaluationdrift"
            className={({ isActive }) =>
              `text-lg px-6 py-3 rounded-xl font-medium transition
            ${isActive ? "bg-xtractyl-green text-xtractyl-white" : "text-xtractyl-outline/70 hover:bg-xtractyl-offwhite/40"}`
            }
          >
            Evaluation Comparison, Drift & Regression
          </NavLink>
        </nav>
      </div>
    </header>
  );
}
