//
//  ProfileSetupView.swift
//  MusicRoom
//

import Foundation
import PhotosUI
import SwiftUI

/// Shown once, right after sign up: pick a display name and an avatar
/// (an uploaded photo, or one of the preset avatars).
struct ProfileSetupView: View {
    @Binding var appState: AppState
    @Environment(Session.self) private var session

    @State private var name = ""
    @State private var gender: AvatarGender = .female
    @State private var avatar: Avatar?
    @State private var photoItem: PhotosPickerItem?

    private var trimmedName: String { name.trimmingCharacters(in: .whitespaces) }
    private var canContinue: Bool { !trimmedName.isEmpty && avatar != nil }

    private let columns = Array(repeating: GridItem(.flexible(), spacing: 12), count: 4)

    var body: some View {
        ZStack {
            CustomColors.background
                .ignoresSafeArea()

            ScrollView {
                VStack(alignment: .leading, spacing: 24) {
                    VStack(alignment: .leading, spacing: 8) {
                        Text("Set Up Your Profile")
                            .font(.system(size: 28, weight: .bold, design: .serif))
                            .foregroundStyle(CustomColors.textPrimary)

                        Text("This is how others see you in events and playlists.")
                            .font(.subheadline)
                            .foregroundStyle(CustomColors.textSecondary)
                    }
                    .padding(.top, 24)

                    avatarHeader

                    VStack(alignment: .leading, spacing: 6) {
                        Text("Display name")
                            .font(.footnote)
                            .foregroundStyle(CustomColors.textSecondary)

                        TextField("Your name", text: $name)
                            .textContentType(.name)
                            .submitLabel(.done)
                            .padding()
                            .background(CustomColors.backgroundSecondary)
                            .clipShape(RoundedRectangle(cornerRadius: 12))
                    }

                    presetPicker

                    Button(action: finish) {
                        Text("Continue")
                            .fontWeight(.medium)
                            .frame(maxWidth: .infinity)
                            .padding()
                            .background(CustomColors.accentPrimary.opacity(canContinue ? 1 : 0.4))
                            .foregroundStyle(.white)
                            .clipShape(RoundedRectangle(cornerRadius: 12))
                    }
                    .disabled(!canContinue)
                }
                .padding(.horizontal, 24)
                .padding(.bottom, 32)
            }
            .scrollDismissesKeyboard(.interactively)
        }
        .onChange(of: photoItem) {
            Task {
                if let data = try? await photoItem?.loadTransferable(type: Data.self) {
                    avatar = .photo(data)
                }
            }
        }
    }

    private var avatarHeader: some View {
        VStack(spacing: 12) {
            AvatarView(avatar: avatar, size: 112)
                .overlay {
                    Circle().stroke(CustomColors.accentPrimary, lineWidth: avatar == nil ? 0 : 3)
                }

            PhotosPicker(selection: $photoItem, matching: .images) {
                Label("Upload a photo", systemImage: "photo.badge.plus")
                    .font(.subheadline.weight(.medium))
                    .foregroundStyle(CustomColors.accentPrimary)
            }
        }
        .frame(maxWidth: .infinity)
    }

    private var presetPicker: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("Or choose an avatar")
                .font(.footnote)
                .foregroundStyle(CustomColors.textSecondary)

            Picker("Avatar style", selection: $gender) {
                ForEach(AvatarGender.allCases) { gender in
                    Text(gender.title).tag(gender)
                }
            }
            .pickerStyle(.segmented)

            LazyVGrid(columns: columns, spacing: 12) {
                ForEach(PresetAvatar.all(for: gender)) { preset in
                    Button {
                        withAnimation(.spring(duration: 0.25)) {
                            avatar = .preset(preset)
                            photoItem = nil
                        }
                    } label: {
                        AvatarView(avatar: .preset(preset), size: 64)
                            .overlay {
                                Circle().stroke(CustomColors.accentPrimary,
                                                lineWidth: avatar == .preset(preset) ? 3 : 0)
                            }
                    }
                    .buttonStyle(.plain)
                }
            }
        }
    }

    private func finish() {
        guard let avatar else { return }
        // Later: send the name and avatar to the backend before moving on.
        session.profile = UserProfile(displayName: trimmedName, avatar: avatar)
        appState = .home
    }
}

#Preview {
    ProfileSetupView(appState: .constant(.profileSetup))
        .environment(Session())
}
