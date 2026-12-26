    // Isolated input replay. The packaged game handles aim, arrows, damage and loot.
    if(FParse::Param(FCommandLine::Get(),TEXT("BowCamera"))){
        const int32 F=++DuelFrame;
        int32 Kind=0;
        FParse::Value(FCommandLine::Get(),TEXT("DuelForm="),Kind);
        const int32 Lead=Kind==0?272:0;
        const int32 Ticks=F<=44?F:F<=44+Lead?44:F-Lead;
        auto Press=[&](FKey Button,bool Down){
            PC->InputKey(FInputKeyEventArgs(nullptr,INPUTDEVICEID_NONE,Button,Down?IE_Pressed:IE_Released,Down?1.f:0.f,false,0));
        };
        auto ClickKey=[&](FKey Button){Press(Button,true);Press(Button,false);};
        if(F==8) ClickKey(EKeys::Enter);
        if(F==35) ClickKey(EKeys::Eight);
        if(F>=36 && F<36+Kind) ClickKey(EKeys::Y);
        if(Kind==0 && F>=44 && F<=316){
            if(F==134){WalkDemo=true;TargetCameraDistance=156.f;}
            if(F==278)WalkDemo=false;
            const double U=(F-44)/272.;
            PC->SetControlRotation(FRotator(-6.*FMath::Sin(U*PI),22.*FMath::Sin(U*2.*PI),0.));
        }
        if(Ticks==45)ClickKey(EKeys::L);
        if(DuelTarget.IsValid() && !KillFrame){
            const auto Aim=DuelTarget->GetActorLocation()+FVector(0,0,Kind==2?22.:0.)-FollowCamera->GetComponentLocation();
            PC->SetControlRotation(Aim.Rotation());
            if(Ticks>=55 && (Ticks-55)%116==0) Press(EKeys::LeftMouseButton,true);
            if(Ticks>=135 && (Ticks-135)%116==0) Press(EKeys::LeftMouseButton,false);
        }
        if(KillFrame){
            if(F<KillFrame+44)AddMovementInput(-GetControlRotation().Vector().GetSafeNormal2D(),.55f);
            const auto Aim=(FallFocus-FollowCamera->GetComponentLocation()).Rotation();
            PC->SetControlRotation(FMath::RInterpTo(PC->GetControlRotation(),Aim,GetWorld()->GetDeltaSeconds(),10.f));
        }
        const int32 Last=Kind==0?712:Kind==1?440:696;
        if(F>=42 && F<=Last && F%2==0){
            const auto Path=FPaths::ProjectSavedDir()/FString::Printf(TEXT("Archery-%d-%04d.png"),Kind,F);
            FScreenshotRequest::RequestScreenshot(Path,false,false);
        }
        if(F==220 || F%120==0 || F==Last){
            UE_LOG(LogTemp,Display,TEXT("Archery form=%d frame=%d hp=%.0f quiver=%d arrow=%d ammo=%d kill=%d"),Kind,F,
                DuelTarget.IsValid()?DuelTarget->Brain.Health:0.f,int(BackQuiver->IsVisible()),int(NockedArrow->IsVisible()),
                Inventory->CountItem(ESurvivalItem::Branch),KillFrame);
        }
        if(F==Last+20)FPlatformMisc::RequestExit(false);
        return;
    }
