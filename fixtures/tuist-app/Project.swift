import ProjectDescription

// Deliberately awkward: no configuration is called Debug, the Dev build has its own bundle id,
// two schemes run the app, and Tuist adds one scheme per target on top of them.
let configurations: [Configuration] = [.debug(name: "Dev"), .release(name: "Release")]

let project = Project(
    name: "Fixture",
    settings: .settings(
        base: ["DEVELOPMENT_TEAM": .string(Environment.developmentTeam.getString(default: ""))],
        configurations: configurations
    ),
    targets: [
        .target(
            name: "Fixture",
            destinations: .iOS,
            product: .app,
            bundleId: "com.example.fixture.tuist",
            deploymentTargets: .iOS("17.0"),
            infoPlist: .extendingDefault(with: ["UILaunchScreen": [:]]),
            sources: ["App/**"],
            dependencies: [.target(name: "FixtureKit")],
            settings: .settings(configurations: [
                .debug(name: "Dev", settings: ["PRODUCT_BUNDLE_IDENTIFIER": "com.example.fixture.tuist.dev"]),
                .release(name: "Release"),
            ])
        ),
        .target(
            name: "FixtureKit",
            destinations: .iOS,
            product: .framework,
            bundleId: "com.example.fixture.tuist.kit",
            deploymentTargets: .iOS("17.0"),
            sources: ["Kit/**"],
            settings: .settings(configurations: configurations)
        ),
    ],
    schemes: [
        .scheme(
            name: "Fixture Dev",
            buildAction: .buildAction(targets: ["Fixture"]),
            runAction: .runAction(configuration: "Dev", executable: "Fixture")
        ),
        .scheme(
            name: "Fixture Release",
            buildAction: .buildAction(targets: ["Fixture"]),
            runAction: .runAction(configuration: "Release", executable: "Fixture")
        ),
    ]
)
