//
//  RootView.swift
//  MusicRoom
//
//  Created by Han Min Thant on 31/8/26.
//

import Foundation
import SwiftUI

struct RootView: View {
    @State private var appState: AppState = .splash
    @AppStorage("alreadyInstalled")  var alreadyInstalled: Bool = false
    @State private var session = Session()

    var body: some View {
        Group {
            switch appState {
            case .splash:
                SplashView(appState: $appState, alreadyInstalled: alreadyInstalled)
            case .onboarding:
                OnBoardingViews(appState: $appState, alreadyInstalled: $alreadyInstalled)
            case .welcome:
                WelcomeView(appState: $appState)
            case .profileSetup:
                ProfileSetupView(appState: $appState)
            case .home:
                HomeView(appState: $appState)
            }
        }
        .environment(session)
        .onChange(of: session.tokens == nil) { _, signedOut in
            if signedOut && (appState == .home || appState == .profileSetup) {
                appState = .welcome
            }
        }
    }
}
