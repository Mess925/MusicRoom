//
//  EditProfileView.swift
//  MusicRoom
//
//  Created by Mess on 12/12/26.
//

import Foundation
import SwiftUI

struct EditProfileView: View {
    @Environment(Session.self) private var session
    @Environment(\.dismiss) private var dismiss
    
    @State private var name: String
//    @State private var email: String
    @State private var avatar: PresetAvatar?
//    @State private var currentPassword = ""
    @State private var saving = false
    @State private var errorMessage: String?
    
    init(profile: UserProfile?, email: String? = nil ) {
        _name = State(initialValue: profile?.displayName ?? "")
        _avatar = State(initialValue: profile?.avatar)
//         _email = State(initialValue: email ?? "")
    }
    
    private var trimmedName: String { name.trimmingCharacters(in: .whitespaces) }
    private var canSave: Bool {!trimmedName.isEmpty && avatar != nil && !saving}
    
    var body: some View {
        NavigationStack {
            ScrollView{
                VStack(alignment: .leading, spacing: 24) {
                    AvatarView(avatar: avatar, size: 112)
                        .frame(maxWidth: .infinity)
                    
                    VStack(alignment: .leading, spacing: 6) {
                        Text("Display Name")
                            .font(.footnote)
                            .foregroundStyle(CustomColors.textSecondary)
                        TextField("Your Name", text: $name)
                            .textContentType(.name)
                            .padding()
                            .background(CustomColors.backgroundSecondary)
                            .clipShape(RoundedRectangle(cornerRadius: 12))
                    }
//                     VStack(alignment: .leading, spacing: 6) {
//                         Text("Email")
//                             .font(.footnote)
//                             .foregroundStyle(CustomColors.textSecondary)
//                         TextField("you@example.com", text: $email)
//                             .textContentType(.emailAddress)
//                             .keyboardType(.emailAddress)
//                             .textInputAutocapitalization(.never)
//                             .autocorrectionDisabled()
//                             .padding()
//                             .background(CustomColors.backgroundSecondary)
//                             .clipShape(RoundedRectangle(cornerRadius: 12))
//                         SecureField("Current password (to change email)", text: $currentPassword)
//                             .textContentType(.password)
//                             .padding()
//                             .background(CustomColors.backgroundSecondary)
//                             .clipShape(RoundedRectangle(cornerRadius: 12))
//                     }
                    AvatarPicker(avatar: $avatar)
                    
                    if let errorMessage {
                        Text(errorMessage)
                            .font(.footnote)
                            .foregroundStyle(.red)
                    }
                }
                .padding(24)
            }
            .scrollDismissesKeyboard(.interactively)
            .background(CustomColors.background)
            .navigationTitle("Edit Profile")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction){
                    Button("Cancel") {dismiss()}
                }
                ToolbarItem(placement: .confirmationAction){
                    Button("Save", action: save)
                        .disabled(!canSave)
                }
            }
            
        }
    }
    private func save() {
        guard let avatar else {return}
        saving = true
        errorMessage = nil
        Task {
            do {
                try await session.updateProfile(UserProfile(displayName: trimmedName, avatar: avatar))
                dismiss()
            }
            catch {
                errorMessage = "Could not Save. Please Check your network connection and try again."
            }
            saving = true
        }
    }
}

#Preview {
    EditProfileView(profile: UserProfile(displayName: "Mess",
                                         avatar: PresetAvatar.all(for: .male)[2], ))
        .environment(Session())
}

