// CEA-005: text for the "About the data" panel. Change dates and sources here; no code edits needed.
var CEA_ABOUT = {
  intro: "What the stage labels mean, where each kind of data comes from, and how the Atlas uses it.",
  stageGroups: [
    { title: "Grid-queue stages (Project Stages row)",
      note: "Steps a proposed project takes to connect to the power grid. Source: grid operators' interconnection queues (FERC, CAISO, ERCOT, SPP, ISO-NE), UK REPD and national lists, April 2026.",
      items: [
        ["Applied", "The developer has asked the grid operator to connect the project."],
        ["Under Study", "The grid operator is studying what the connection needs."],
        ["Agreement Signed", "The developer and the grid operator signed the connection agreement."],
        ["Permitted", "The project has its permits to build."],
        ["Under Construction", "Building has started."]
      ] },
    { title: "EIA stages (US projects from EIA-860M)",
      note: "Government approvals and building progress, reported monthly to the U.S. Energy Information Administration.",
      link: ["EIA-860 status codes", "https://docs.catalyst.coop/pudl/en/v2026.8.0/_downloads/c98ae04f9cde110c41226fee4b07543c/eia860_instructions_2029-07-31.pdf"],
      items: [
        ["Planned", "Planned; approvals not yet started; no building."],
        ["Approvals pending", "Approvals asked for; no building yet."],
        ["Approved", "Approvals received; no building yet."],
        ["Under construction (up to 50%)", "Building has started."],
        ["Under construction (over 50%)", "More than half built."],
        ["Built, testing", "Finished, not yet in commercial service."]
      ] }
  ],
  sources: [
    ["USGS Large-Scale Solar Photovoltaic Database v4.0 (April 2026)", "https://energy.usgs.gov/uspvdb/",
     "Map services and data are available from Large-Scale Solar Photovoltaic Database, provided by the U.S. Geological Survey and Lawrence Berkeley National Laboratory via https://energy.usgs.gov/uspvdb"],
    ["USGS U.S. Wind Turbine Database v9.1 (September 2026)", "https://energy.usgs.gov/uswtdb/",
     "Map services and data are available from U.S. Wind Turbine Database, provided by the U.S. Geological Survey, American Clean Power Association, and Lawrence Berkeley National Laboratory via https://energy.usgs.gov/uswtdb"],
    ["EIA-860M Monthly Generator Inventory (October 2026)", "https://www.eia.gov/electricity/data/eia860m/",
     "Source: U.S. Energy Information Administration (November 2026)"],
    ["Grid-queue projects (April 2026)", "", "FERC and ISO interconnection queues (CAISO, ERCOT, SPP, ISO-NE), UK REPD and national lists, as gathered for the Atlas."],
    ["Atlas project lists (April 2026)", "", "Hand-gathered from public project announcements and reports."]
  ],
  use: [
    "US data is refreshed quarterly.",
    "Canceled, postponed and retired projects are left out.",
    "Wind turbines are grouped into wind farms.",
    "A US government record is not added when the Atlas already shows the same project (same name nearby, or within 3 km and a similar size)."
  ]
};
