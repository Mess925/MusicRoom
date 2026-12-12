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
    @State private var editing = false
    
    var body: some View {
        VStack (spacing: 16){
            AvatarView(avatar: session.profile?.avatar, size: 112)
            Text(session.profile?.displayName ?? "NO NAME")
                .font(.system(size: 28, weight: .bold, design: .serif))
                .foregroundStyle(CustomColors.textPrimary)
            Text(session.email ?? "")
                .font(.subheadline)
                .foregroundStyle(CustomColors.textSecondary)
            Button("Edit Profile"){
                editing = true
            }
            .fontWeight(.medium)
            .foregroundStyle(CustomColors.accentPrimary)
            Spacer()
            Button(role: .destructive){
                Task { await session.signOut()
                    appState = .welcome
                }
            }label: {
                Text("Sign Out")
                    .fontWeight(.medium)
                    .frame(maxWidth: .infinity)
                    .padding()
                    .foregroundStyle(.red)
            }
        }
        .padding(.horizontal, 24)
        .padding(.vertical, 40)
        .task { await session.loadMe() }
        .sheet(isPresented: $editing) {
            EditProfileView(profile: session.profile, email: session.email)
        }
    }
}


#Preview {
    let session = Session()
    session.email = "test@example.com"
    session.profile = UserProfile(displayName: "Mess",
                                  avatar: PresetAvatar.all(for: .male)[2])
    return ProfileView(appState: .constant(.home))
        .environment(session)
}
