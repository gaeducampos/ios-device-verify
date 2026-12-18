import FixtureKit
import SwiftUI

@main
struct FixtureApp: App {
    init() {
        print("[Fixture] launched")
    }

    var body: some Scene {
        WindowGroup {
            Text(Greeting.text)
                .accessibilityIdentifier("greeting")
        }
    }
}
