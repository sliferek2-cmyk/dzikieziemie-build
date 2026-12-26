    // Isolated input replay. The packaged game handles aim, arrows, damage and loot.
    if(FParse::Param(FCommandLine::Get(),TEXT("BowCamera"))){
        const int32 F=++DuelFrame;
        int32 Kind=0;
        FParse::Value(FCommandLine::Get(),TEXT("DuelForm="),Kind);
        int32 Tier=0;
        FParse::Value(FCommandLine::Get(),TEXT("BowTier="),Tier);
        const int32 Lead=Tier==9?120:0;
        const int32 Ticks=F<=44?F:F<=44+Lead?44:F-Lead;
        auto Press=[&](FKey Button,bool Down){
            PC->InputKey(FInputKeyEventArgs(nullptr,INPUTDEVICEID_NONE,Button,Down?IE_Pressed:IE_Released,Down?1.f:0.f,false,0));
        };
        auto ClickKey=[&](FKey Button){Press(Button,true);Press(Button,false);};
        if(F==8) ClickKey(EKeys::Enter);
        if(F==31){
            // Free one slot in the isolated arena arsenal for the actual workshop product.
            for(int32 I=0;I<SurvivalInventory::Slots;++I){
                if(Inventory->GetSlot(I).Type==SurvivalInventory::Item::WoodenClub){Inventory->RemoveItem(I,1);break;}
            }
            DzLoot::Bag Bag;
            const int32 Region=DzHabitat::Order[Tier];
            for(int& Qty:Bag.stock[Region])Qty=8;
            auto Result=DzExpedition::make(Bag,Region,6,[this](SurvivalInventory::Item Product){
                return Inventory->AddItem(static_cast<ESurvivalItem>(Product),1)==1;
            });
            if(Result!=DzExpedition::Result::Done){FPlatformMisc::RequestExit(false);return;}
            for(int32 I=0;I<SurvivalInventory::Slots;++I)
                if(Inventory->GetSlot(I).Type==SurvivalInventory::BowAt(Tier))Inventory->EquipTo(I,11);
        }
        if(F==35) ClickKey(EKeys::Eight);
        if(F>=36 && F<36+Kind) ClickKey(EKeys::Y);
        if(Tier==9 && F==50){WalkDemo=true;TargetCameraDistance=164.f;}
        if(Tier==9 && F==146)WalkDemo=false;
        if(F==40 && CombatWeapon()!=SurvivalInventory::BowAt(Tier)){
            UE_LOG(LogTemp,Error,TEXT("Archery equip failed"));
            FPlatformMisc::RequestExit(false);return;
        }
        if(Ticks==159 || (Ticks==267 && Tier==0)){
            if(!TourEye.IsValid())TourEye=GetWorld()->SpawnActor<ACameraActor>();
            if(TourEye.IsValid()){
                TourEye->GetCameraComponent()->SetFieldOfView(51.f);
                PC->SetViewTarget(TourEye.Get());
            }
        }
        if(Ticks==229 || Ticks==449)PC->SetViewTarget(this);
        if(TourEye.IsValid() && DuelTarget.IsValid() && !KillFrame){
            const auto FocusPoint=DuelTarget->GetActorLocation()+FVector(0,0,18.);
            const double Arc=Ticks<250?Ticks-159:Ticks-267;
            const auto Eye=FocusPoint+FVector(-226.+Arc*.45,274.,44.);
            TourEye->SetActorLocationAndRotation(Eye,(FocusPoint-Eye).Rotation());
        }
        if(Ticks==273 || Ticks==171 || Ticks==344 || Ticks==394)
            UE_LOG(LogTemp,Display,TEXT("Archer check tier=%d tick=%d embedded=%d"),Tier,Ticks,DuelTarget.IsValid()?DuelTarget->ArrowCount():0);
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
        const int32 Last=520;
        if(F>=42 && F<=Last && F%2==0){
            const auto Path=FPaths::ProjectSavedDir()/FString::Printf(TEXT("Archery-%d-%04d.png"),Tier,F);
            FScreenshotRequest::RequestScreenshot(Path,false,false);
        }
        if(F==220 || F%120==0 || F==Last){
            UE_LOG(LogTemp,Display,TEXT("Archery form=%d frame=%d hp=%.0f quiver=%d arrow=%d ammo=%d kill=%d"),Kind,F,
                DuelTarget.IsValid()?DuelTarget->Brain.Health:0.f,int(BowCase->IsVisible()),int(DrawArrow->IsVisible()),
                Inventory->CountItem(ESurvivalItem::Branch),KillFrame);
        }
        if(F==Last+20)FPlatformMisc::RequestExit(false);
        return;
    }
