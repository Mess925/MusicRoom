//
//  SignInView.swift
//  MusicRoom
//
//  Created by Han Min Thant on 2/9/26.
//


import Foundation
import SwiftUI

struct SignInView: View {
    @Binding var appState: AppState
    @State private var email = ""
    @State private var password = ""
    @State private var isLoading = false
    @State private var errorMessage: String?
    @Environment(Session.self) private var session

    private var trimmedEmail: String { email.trimmingCharacters(in: .whitespaces) }
    private var canSubmit: Bool { !trimmedEmail.isEmpty && !password.isEmpty }

    private func signIn() async {
        isLoading = true
        errorMessage = nil
        
        do {
            try await session.signIn(email: trimmedEmail, password: password)
            appState = AppState.home
        }
        catch APIError.server(status: 401) {
            errorMessage = "Wrong email or password."
        }
        catch APIError.server(status: 429) {
            errorMessage =  "Too many tries. Please wait a minute and try again."
        }
        catch {
            errorMessage = "Could not reach the Server. Please try again Later."
        }
        isLoading = false
    }
    
    var body: some View {
        ZStack {
                CustomColors.background
                    .ignoresSafeArea()
                
                ScrollView {
                    VStack(alignment: .leading, spacing: 24) {
                        VStack(alignment: .leading, spacing: 8) {
                            Text("Welcome Back")
                                .font(.system(size: 28, weight: .bold, design: .serif))
                                .foregroundStyle(CustomColors.textPrimary)
                            
                            Text("Sign in to enjoy the music with your loved ones.")
                                .font(.subheadline)
                                .foregroundStyle(CustomColors.textSecondary)
                        }
                        .padding(.top, 24)
                        
                        VStack(spacing: 16) {
                            VStack(alignment: .leading, spacing: 6) {
                                Text("Email")
                                    .font(.footnote)
                                    .foregroundStyle(CustomColors.textSecondary)
                                
                                TextField("you@example.com", text: $email)
                                    .textInputAutocapitalization(.never)
                                    .keyboardType(.emailAddress)
                                    .autocorrectionDisabled()
                                    .padding()
                                    .background(CustomColors.backgroundSecondary)
                                    .clipShape(RoundedRectangle(cornerRadius: 12))
                            }
                            
                            VStack(alignment: .leading, spacing: 6) {
                                Text("Password")
                                    .font(.footnote)
                                    .foregroundStyle(CustomColors.textSecondary)
                                
                                SecureField("Enter your password", text: $password)
                                    .padding()
                                    .background(CustomColors.backgroundSecondary)
                                    .clipShape(RoundedRectangle(cornerRadius: 12))
                            }
                            
                            HStack {
                                Spacer()
                                NavigationLink {
                                    ForgotPasswordView()
                                }
                                label: {
                                    Text("Forgot password?")
                                        .font(.footnote)
                                        .foregroundStyle(CustomColors.accentPrimary)
                                        .underline(true, pattern: .dash, color: CustomColors.accentPrimary)
                                }
                            }
                            if let errorMessage{
                                Text(errorMessage)
                                    .font(.footnote)
                                    .foregroundStyle(.red)
                            }
                        }
                        
                        Button {
                            Task { await signIn() }
                        } label: {
                            Group{
                                if isLoading {
                                    ProgressView()
                                        .tint(.white)
                                }else{
                                    Text("Sign In")
                                        .fontWeight(.medium)
                                }
                            }
                            .frame(maxWidth: .infinity)
                                .padding()
                                .background(CustomColors.accentPrimary.opacity(canSubmit ? 1 : 0.4))
                                .foregroundStyle(.white)
                                .clipShape(RoundedRectangle(cornerRadius: 12))
                        }
                        .disabled(!canSubmit || isLoading)
                        
                        HStack(spacing: 4) {
                            Text("Don't have an account?")
                                .foregroundStyle(CustomColors.textSecondary)
                            NavigationLink {
                                SignUpView(appState: $appState)
                            } label: {
                                Text("Sign up")
                                    .foregroundStyle(CustomColors.accentPrimary)
                                    .fontWeight(.semibold)
                            }
                        }
                        .font(.footnote)
                        .frame(maxWidth: .infinity)
                    }
                    .padding(.horizontal, 24)
                }
            }
    }
}

#Preview {
    SignInView(appState: .constant(.welcome))
        .environment(Session())
}
