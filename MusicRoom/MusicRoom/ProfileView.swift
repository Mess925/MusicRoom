//
//  ProfileView.swift
//  MusicRoom
//
//  Created by Mess on 1/10/26.
//

import Foundation
import SwiftUI

struct ProfileView: View {
    @Binding var appState: AppState
    @Environment(Session.self) private var session
    
    var body: some View {
        VStack{
            Text("HELLO")
            Text("HI")
                .background(Color.yellow, in: Capsule())
            Button("Sign Out", role: .destructive)
            {
                Task { await session.signOut()
                    appState = .welcome}
                
            }
        }
    }
}


#Preview {
    ProfileView(appState: .constant(.home))
        .environment(Session())
}
